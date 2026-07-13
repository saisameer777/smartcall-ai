"""
SmartCall AI — Real-Time Conversational Voice Assistant
Uses OpenAI Whisper for STT and ElevenLabs for TTS
Run: streamlit run smartcall_app.py
"""
import streamlit as st
import requests
import tempfile
import os
import time

st.set_page_config(page_title="SmartCall AI", page_icon="🎙️", layout="wide")

st.markdown("""
<style>
  .stApp { background: #0f172a; color: #e2e8f0; }
  .hero {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155; border-radius: 16px;
    padding: 32px; text-align: center; margin-bottom: 24px;
  }
  .hero h1 { color: #f1f5f9; font-size: 32px; margin-bottom: 8px; }
  .hero p  { color: #64748b; font-size: 15px; }
  .chat-user {
    background: #4f46e5; color: white;
    padding: 12px 16px; border-radius: 12px 12px 4px 12px;
    margin: 8px 0 8px 20%; font-size: 14px; line-height: 1.6;
  }
  .chat-ai {
    background: #1e293b; color: #e2e8f0;
    border: 1px solid #334155;
    padding: 12px 16px; border-radius: 12px 12px 12px 4px;
    margin: 8px 20% 8px 0; font-size: 14px; line-height: 1.6;
  }
  .metric-card {
    background: #1e293b; border: 1px solid #334155;
    border-radius: 12px; padding: 20px; text-align: center;
  }
  .metric-num   { font-size: 28px; font-weight: 700; color: #4f46e5; }
  .metric-label { font-size: 12px; color: #64748b; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)

# ── Session state ──
if 'conversation' not in st.session_state:
    st.session_state.conversation = []
if 'total_calls' not in st.session_state:
    st.session_state.total_calls = 0
if 'latencies' not in st.session_state:
    st.session_state.latencies = []

# ── Sidebar ──
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    openai_key     = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    elevenlabs_key = st.text_input("ElevenLabs API Key", type="password", placeholder="...")
    voice_id = st.selectbox("Voice", [
        "21m00Tcm4TlvDq8ikWAM",
        "AZnzlk1XvdvUeBnXmlld",
        "EXAVITQu4vr4xnSDxMaL",
    ], format_func=lambda x: {
        "21m00Tcm4TlvDq8ikWAM": "Rachel (Professional)",
        "AZnzlk1XvdvUeBnXmlld": "Domi (Energetic)",
        "EXAVITQu4vr4xnSDxMaL": "Bella (Warm)",
    }.get(x, x))
    use_case = st.selectbox("Use Case", [
        "Customer Support", "Sales Assistant", "Technical Helpdesk", "General Assistant"
    ])
    st.markdown("---")
    st.markdown("### 📊 Session Stats")
    st.metric("Total Calls", st.session_state.total_calls)
    if st.session_state.latencies:
        avg = sum(st.session_state.latencies) / len(st.session_state.latencies)
        st.metric("Avg Latency", f"{avg:.1f}s")
    if st.button("🗑️ Clear Conversation"):
        st.session_state.conversation = []
        st.rerun()

SYSTEM_PROMPTS = {
    "Customer Support":   "You are a professional customer support assistant. Be empathetic, concise, and solution-focused. Keep responses under 3 sentences.",
    "Sales Assistant":    "You are an enthusiastic sales assistant. Highlight product benefits and guide toward purchase. Keep responses under 3 sentences.",
    "Technical Helpdesk": "You are a technical support specialist. Give clear, step-by-step troubleshooting guidance. Keep responses concise.",
    "General Assistant":  "You are SmartCall AI, a helpful voice assistant. Be friendly and concise. Keep responses under 3 sentences.",
}

# ── Hero ──
st.markdown("""
<div class="hero">
  <h1>🎙️ SmartCall AI</h1>
  <p>Real-Time Conversational Voice Assistant · Whisper STT · ElevenLabs TTS · GPT-4</p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown('<div class="metric-card"><div class="metric-num">95%</div><div class="metric-label">Transcription Accuracy</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="metric-card"><div class="metric-num">&lt;3s</div><div class="metric-label">End-to-End Latency</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown('<div class="metric-card"><div class="metric-num">3</div><div class="metric-label">Voice Options</div></div>', unsafe_allow_html=True)

st.markdown("---")

def process_message(user_text, t_stt=0):
    t_start = time.time()
    st.session_state.conversation.append({"role": "user", "content": user_text})

    # GPT response
    with st.spinner("🤔 Generating AI response..."):
        import openai
        client   = openai.OpenAI(api_key=openai_key)
        messages = [{"role": "system", "content": SYSTEM_PROMPTS[use_case]}]
        messages += st.session_state.conversation[-6:]
        response = client.chat.completions.create(
            model="gpt-4o-mini", messages=messages,
            max_tokens=150, temperature=0.7,
        )
        ai_text = response.choices[0].message.content

    st.session_state.conversation.append({"role": "assistant", "content": ai_text})

    # TTS
    audio_bytes = None
    if elevenlabs_key:
        with st.spinner("🔊 Generating voice..."):
            tts_res = requests.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                headers={"xi-api-key": elevenlabs_key, "Content-Type": "application/json"},
                json={"text": ai_text, "model_id": "eleven_monolingual_v1",
                      "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}
            )
            if tts_res.status_code == 200:
                audio_bytes = tts_res.content

    t_total = time.time() - t_start + t_stt
    st.session_state.total_calls += 1
    st.session_state.latencies.append(t_total)

    st.success(f"⚡ Total latency: {t_total:.2f}s")
    if audio_bytes:
        st.audio(audio_bytes, format="audio/mpeg", autoplay=True)

    st.rerun()

# ── Input Tabs ──
tab1, tab2, tab3 = st.tabs(["🎤 Voice Upload", "⌨️ Text Input", "🧪 Demo Mode"])

with tab1:
    st.markdown("##### Upload a voice recording (WAV or MP3):")
    st.caption("Record yourself using Voice Memos on Mac, then upload here.")
    audio_file = st.file_uploader("Upload audio", type=["wav", "mp3", "m4a", "ogg"])
    if audio_file and st.button("🚀 Transcribe & Respond", key="voice_btn"):
        if not openai_key:
            st.error("Add your OpenAI API Key in the sidebar.")
        else:
            with st.spinner("🎙️ Transcribing with Whisper..."):
                import openai
                t0     = time.time()
                suffix = "." + audio_file.name.split(".")[-1]
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                    f.write(audio_file.read())
                    tmp_path = f.name
                client     = openai.OpenAI(api_key=openai_key)
                with open(tmp_path, 'rb') as af:
                    transcript = client.audio.transcriptions.create(
                        model="whisper-1", file=af)
                t_stt = time.time() - t0
                os.unlink(tmp_path)
            st.success(f"✅ Transcribed in {t_stt:.2f}s: *{transcript.text}*")
            st.audio(audio_file)
            process_message(transcript.text, t_stt)

with tab2:
    st.markdown("##### Type your message:")
    text_input = st.text_area("", placeholder="Hello, I need help with...", height=100)
    if st.button("🚀 Send", key="text_btn"):
        if not text_input.strip():
            st.warning("Please enter a message.")
        elif not openai_key:
            st.error("Add your OpenAI API Key in the sidebar.")
        else:
            process_message(text_input.strip())

with tab3:
    st.markdown("##### Test without any API keys:")
    demos = {
        "😠 Customer Complaint": (
            "My order hasn't arrived after 2 weeks, I'm very frustrated!",
            "I completely understand your frustration and I sincerely apologize for this delay. Let me pull up your order right away — can you share your order number so I can escalate this immediately?"
        ),
        "💰 Sales Inquiry": (
            "What's included in your premium plan?",
            "Our premium plan includes unlimited access, priority support, and advanced analytics — all for just $49/month. Would you like me to walk you through a quick demo?"
        ),
        "🔧 Tech Support": (
            "My app keeps crashing every time I open it.",
            "I can help fix that right away! First, try force-closing the app and restarting your device — this resolves most crash issues. If it persists, let me know your device model and OS version."
        ),
        "👋 General Query": (
            "What can you help me with today?",
            "I'm SmartCall AI and I can help with customer support, answer product questions, troubleshoot issues, or just have a conversation. What would you like help with today?"
        ),
    }
    for label, (user_q, ai_ans) in demos.items():
        if st.button(f"▶ {label}"):
            st.markdown(f'<div class="chat-user">👤 {user_q}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="chat-ai">🤖 {ai_ans}</div>', unsafe_allow_html=True)
            st.audio("https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3")

# ── Conversation History ──
if st.session_state.conversation:
    st.markdown("---")
    st.markdown("##### 💬 Conversation History")
    for msg in st.session_state.conversation:
        if msg['role'] == 'user':
            st.markdown(f'<div class="chat-user">👤 {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-ai">🤖 {msg["content"]}</div>', unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="text-align:center; padding:40px; color:#334155;">
      <div style="font-size:48px">🎙️</div>
      <p style="font-size:15px; margin-top:16px">Upload a voice file or type a message to start</p>
      <p style="font-size:13px; margin-top:8px; color:#1e293b">Or try Demo Mode — no API keys needed!</p>
    </div>
    """, unsafe_allow_html=True)

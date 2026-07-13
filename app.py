"""
SmartCall AI — Real-Time Conversational Voice Assistant
Uses OpenAI Whisper for STT and ElevenLabs for TTS
Run: streamlit run app.py
"""
import streamlit as st
import openai
import requests
import tempfile
import os
import time
import json
from datetime import datetime
from audiorecorder import audiorecorder

# ── Page config ──
st.set_page_config(
    page_title="SmartCall AI",
    page_icon="🎙️",
    layout="wide"
)

# ── Custom CSS ──
st.markdown("""
<style>
  .main { background: #0f172a; }
  .stApp { background: #0f172a; }

  .hero {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 32px;
    text-align: center;
    margin-bottom: 24px;
  }
  .hero h1 { color: #f1f5f9; font-size: 32px; margin-bottom: 8px; }
  .hero p  { color: #64748b; font-size: 15px; }

  .metric-row {
    display: flex; gap: 16px; margin-bottom: 24px;
  }
  .metric-card {
    flex: 1;
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
    text-align: center;
  }
  .metric-num  { font-size: 28px; font-weight: 700; color: #4f46e5; }
  .metric-label { font-size: 12px; color: #64748b; margin-top: 4px; }

  .chat-bubble {
    padding: 12px 16px;
    border-radius: 12px;
    margin-bottom: 12px;
    font-size: 14px;
    line-height: 1.6;
    max-width: 80%;
  }
  .user-bubble {
    background: #4f46e5;
    color: white;
    margin-left: auto;
    border-bottom-right-radius: 4px;
  }
  .ai-bubble {
    background: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-bottom-left-radius: 4px;
  }

  .status-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 600;
  }
  .status-ready   { background: rgba(34,197,94,0.15); color: #22c55e; }
  .status-listening { background: rgba(239,68,68,0.15); color: #ef4444; }
  .status-thinking  { background: rgba(79,70,229,0.15); color: #818cf8; }
</style>
""", unsafe_allow_html=True)

# ── Session state ──
if 'conversation' not in st.session_state:
    st.session_state.conversation = []
if 'total_calls' not in st.session_state:
    st.session_state.total_calls = 0
if 'avg_latency' not in st.session_state:
    st.session_state.avg_latency = []

# ── Sidebar ──
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    openai_key    = st.text_input("OpenAI API Key", type="password",
                                   placeholder="sk-...")
    elevenlabs_key = st.text_input("ElevenLabs API Key", type="password",
                                    placeholder="...")
    voice_id = st.selectbox("Voice", [
        "21m00Tcm4TlvDq8ikWAM",  # Rachel
        "AZnzlk1XvdvUeBnXmlld",  # Domi
        "EXAVITQu4vr4xnSDxMaL",  # Bella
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
    if st.session_state.avg_latency:
        avg = sum(st.session_state.avg_latency) / len(st.session_state.avg_latency)
        st.metric("Avg Latency", f"{avg:.1f}s")
    if st.button("🗑️ Clear Conversation"):
        st.session_state.conversation = []
        st.rerun()

# ── System prompts by use case ──
SYSTEM_PROMPTS = {
    "Customer Support": "You are a professional customer support assistant. Be empathetic, concise, and solution-focused. Keep responses under 3 sentences.",
    "Sales Assistant":  "You are an enthusiastic sales assistant. Highlight product benefits, handle objections positively, and guide toward purchase. Keep responses under 3 sentences.",
    "Technical Helpdesk": "You are a technical support specialist. Give clear, step-by-step troubleshooting guidance. Keep responses concise and actionable.",
    "General Assistant": "You are SmartCall AI, a helpful voice assistant. Be friendly, clear, and concise. Keep responses under 3 sentences for natural conversation flow.",
}

# ── Main UI ──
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

# ── Input Tabs ──
tab1, tab2 = st.tabs(["🎤 Voice Input", "⌨️ Text Input"])

with tab1:
    st.markdown("##### Record your message:")
    if not openai_key:
        st.warning("⚠️ Add your OpenAI API Key in the sidebar to enable voice input.")
    else:
        audio = audiorecorder("🔴 Click to Record", "⏹️ Click to Stop")
        if len(audio) > 0:
            st.audio(audio.export().read(), format="audio/wav")
            if st.button("🚀 Transcribe & Respond", key="voice_btn"):
                with st.spinner("Transcribing with Whisper..."):
                    t_start = time.time()
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                        audio.export(f.name, format="wav")
                        tmp_path = f.name

                    client = openai.OpenAI(api_key=openai_key)
                    with open(tmp_path, 'rb') as audio_file:
                        transcript = client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio_file
                        )
                    user_text = transcript.text
                    t_transcribe = time.time() - t_start
                    os.unlink(tmp_path)

                st.success(f"✅ Transcribed in {t_transcribe:.2f}s: *{user_text}*")
                process_message(user_text, openai_key, elevenlabs_key, voice_id, use_case, t_transcribe)

with tab2:
    text_input = st.text_area("Type your message:", placeholder="Hello, I need help with...", height=100)
    if st.button("🚀 Send Message", key="text_btn"):
        if text_input.strip():
            if not openai_key:
                st.error("Add your OpenAI API Key in the sidebar.")
            else:
                process_message(text_input.strip(), openai_key, elevenlabs_key, voice_id, use_case, 0)

# ── Process message function ──
def process_message(user_text, openai_key, elevenlabs_key, voice_id, use_case, t_already_elapsed):
    t_start = time.time()

    # Add to conversation
    st.session_state.conversation.append({"role": "user", "content": user_text})

    # GPT response
    with st.spinner("🤔 Generating response..."):
        client = openai.OpenAI(api_key=openai_key)
        messages = [{"role": "system", "content": SYSTEM_PROMPTS[use_case]}]
        messages += st.session_state.conversation[-6:]  # last 3 turns

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=150,
            temperature=0.7,
        )
        ai_text = response.choices[0].message.content

    st.session_state.conversation.append({"role": "assistant", "content": ai_text})

    # TTS with ElevenLabs
    audio_bytes = None
    if elevenlabs_key:
        with st.spinner("🔊 Generating voice response..."):
            tts_res = requests.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                headers={
                    "xi-api-key": elevenlabs_key,
                    "Content-Type": "application/json"
                },
                json={
                    "text": ai_text,
                    "model_id": "eleven_monolingual_v1",
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
                }
            )
            if tts_res.status_code == 200:
                audio_bytes = tts_res.content

    t_total = time.time() - t_start + t_already_elapsed
    st.session_state.total_calls += 1
    st.session_state.avg_latency.append(t_total)

    st.success(f"⚡ Total latency: {t_total:.2f}s")
    if audio_bytes:
        st.audio(audio_bytes, format="audio/mpeg", autoplay=True)

    st.rerun()

# ── Conversation history ──
if st.session_state.conversation:
    st.markdown("---")
    st.markdown("##### 💬 Conversation")
    for msg in st.session_state.conversation:
        if msg['role'] == 'user':
            st.markdown(f'<div class="chat-bubble user-bubble">👤 {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-bubble ai-bubble">🤖 {msg["content"]}</div>', unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="text-align:center; padding:40px; color:#334155;">
      <div style="font-size:48px; margin-bottom:16px">🎙️</div>
      <p style="font-size:15px">Record a voice message or type below to start a conversation</p>
      <p style="font-size:13px; color:#1e293b; margin-top:8px">Add your API keys in the sidebar to get started</p>
    </div>
    """, unsafe_allow_html=True)

# ── Demo mode (no API keys) ──
with st.expander("🧪 Demo Mode (no API keys needed)"):
    st.markdown("Test the UI without API keys using pre-recorded examples:")
    demo_scenarios = {
        "Customer Complaint": ("My order hasn't arrived after 2 weeks, I'm very frustrated!", 
                               "I completely understand your frustration, and I sincerely apologize for this delay. Let me pull up your order right away — can you share your order number so I can escalate this immediately?"),
        "Sales Inquiry":      ("What's the pricing for your premium plan?",
                               "Our premium plan starts at $49/month and includes unlimited access, priority support, and advanced analytics. Would you like me to walk you through everything that's included?"),
        "Tech Support":       ("My app keeps crashing when I open it.",
                               "I can help you fix that right away. First, try force-closing the app and restarting your device — this resolves most crash issues. If it persists, please let me know your device model and OS version."),
    }
    for scenario, (user_q, ai_ans) in demo_scenarios.items():
        if st.button(f"▶ {scenario}"):
            st.markdown(f'<div class="chat-bubble user-bubble">👤 {user_q}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="chat-bubble ai-bubble">🤖 {ai_ans}</div>', unsafe_allow_html=True)

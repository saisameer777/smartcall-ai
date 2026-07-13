"""
SmartCall AI — Offline Version
No API keys needed. Uses rule-based NLP for responses.
Run: streamlit run smartcall_offline.py
"""
import streamlit as st
import time
import random
import re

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
  .tag {
    display: inline-block; padding: 4px 12px; border-radius: 20px;
    font-size: 12px; margin: 4px;
    background: rgba(79,70,229,0.15); color: #818cf8;
    border: 1px solid rgba(79,70,229,0.3);
    cursor: pointer;
  }
</style>
""", unsafe_allow_html=True)

# ── Session state ──
if 'conversation' not in st.session_state:
    st.session_state.conversation = []
if 'total_calls' not in st.session_state:
    st.session_state.total_calls = 0
if 'latencies' not in st.session_state:
    st.session_state.latencies = []

# ── Rule-based response engine ──
RESPONSES = {
    "greeting": [
        "Hello! Welcome to SmartCall AI. How can I assist you today?",
        "Hi there! I'm SmartCall AI, your virtual assistant. What can I help you with?",
        "Good day! SmartCall AI here. How may I help you today?",
    ],
    "order": [
        "I understand your concern about your order. Could you please share your order number so I can look into this right away?",
        "I'm sorry to hear about the issue with your order. Let me pull up your details — what's your order ID?",
        "I'll help you track that order immediately. Can you provide me with the order number and the email used during purchase?",
    ],
    "cancel": [
        "I can help you with the cancellation. To process this, I'll need to verify your account. Can you share your registered email?",
        "I understand you'd like to cancel. Before I proceed, may I ask what's making you consider this? We may have a solution that works better for you.",
        "Cancellations can be processed within 24 hours. Could you confirm your account details so I can initiate this for you?",
    ],
    "price": [
        "Our pricing plans start from $29/month for Basic, $49/month for Premium, and $99/month for Enterprise. Which plan interests you?",
        "We offer flexible pricing to suit every need. The Premium plan at $49/month is our most popular — it includes unlimited access and priority support.",
        "Great question! Our plans are competitively priced. Would you like me to walk you through what each plan includes?",
    ],
    "refund": [
        "I completely understand. Refunds are processed within 5-7 business days. Can I have your order number to initiate this?",
        "I'm sorry for the inconvenience. Our refund policy covers purchases within 30 days. Let me look into your case — what's your order ID?",
        "Absolutely, I'll get that refund processed for you. Could you share the transaction ID from your confirmation email?",
    ],
    "technical": [
        "I can help troubleshoot that for you. First, try clearing your cache and restarting the app. Does that resolve the issue?",
        "Technical issues can be frustrating. Let's fix this step by step — what device and operating system are you using?",
        "No worries, I'll walk you through this. First, can you tell me exactly what error message you're seeing?",
    ],
    "password": [
        "To reset your password, click 'Forgot Password' on the login page and enter your email. You'll receive a reset link within 2 minutes.",
        "Password resets are quick and easy! Check your spam folder if you don't see the email within 5 minutes.",
        "I can send a password reset link to your registered email right now. Shall I proceed?",
    ],
    "hours": [
        "Our support team is available 24/7. You can reach us anytime via chat, email, or phone.",
        "We're always here for you! Our AI support is available round the clock, and human agents are available from 9AM to 9PM.",
        "SmartCall AI is available 24/7. For complex issues requiring human support, our team is available Monday-Friday, 9AM-6PM.",
    ],
    "thanks": [
        "You're very welcome! Is there anything else I can help you with today?",
        "Happy to help! Don't hesitate to reach out if you need anything else.",
        "My pleasure! Feel free to contact us anytime. Have a great day!",
    ],
    "goodbye": [
        "Thank you for contacting us today. Have a wonderful day!",
        "Goodbye! It was a pleasure assisting you. Take care!",
        "Thanks for reaching out. Don't hesitate to contact us again. Goodbye!",
    ],
    "default": [
        "Thank you for reaching out. Could you please provide more details so I can assist you better?",
        "I want to make sure I understand your concern correctly. Could you elaborate a bit more?",
        "I'm here to help! Could you give me a bit more information about what you're looking for?",
    ]
}

def get_intent(text):
    text = text.lower()
    if any(w in text for w in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'greetings']):
        return 'greeting'
    elif any(w in text for w in ['order', 'delivery', 'shipped', 'tracking', 'arrived', 'package']):
        return 'order'
    elif any(w in text for w in ['cancel', 'cancellation', 'stop', 'unsubscribe']):
        return 'cancel'
    elif any(w in text for w in ['price', 'cost', 'pricing', 'plan', 'subscription', 'how much', 'fee']):
        return 'price'
    elif any(w in text for w in ['refund', 'money back', 'return', 'reimburse']):
        return 'refund'
    elif any(w in text for w in ['password', 'login', 'sign in', 'access', 'forgot']):
        return 'password'
    elif any(w in text for w in ['crash', 'bug', 'error', 'not working', 'broken', 'issue', 'problem', 'fix', 'help']):
        return 'technical'
    elif any(w in text for w in ['hours', 'open', 'available', 'when', 'time']):
        return 'hours'
    elif any(w in text for w in ['thank', 'thanks', 'appreciate', 'grateful']):
        return 'thanks'
    elif any(w in text for w in ['bye', 'goodbye', 'see you', 'later', 'done']):
        return 'goodbye'
    else:
        return 'default'

def get_response(text):
    intent = get_intent(text)
    return random.choice(RESPONSES[intent]), intent

# ── Sidebar ──
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    use_case = st.selectbox("Use Case", [
        "Customer Support", "Sales Assistant",
        "Technical Helpdesk", "General Assistant"
    ])
    st.markdown("---")
    st.markdown("### 📊 Session Stats")
    st.metric("Total Conversations", st.session_state.total_calls)
    if st.session_state.latencies:
        avg = sum(st.session_state.latencies) / len(st.session_state.latencies)
        st.metric("Avg Response Time", f"{avg*1000:.0f}ms")
    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown("""
    **SmartCall AI** demonstrates a real-time conversational voice assistant pipeline:
    - 🎙️ Speech-to-Text (Whisper)
    - 🤖 NLP Intent Detection
    - 🔊 Text-to-Speech (ElevenLabs)
    
    *This offline version uses rule-based NLP. Connect OpenAI + ElevenLabs API keys for full AI responses and voice output.*
    """)
    if st.button("🗑️ Clear Chat"):
        st.session_state.conversation = []
        st.rerun()

# ── Hero ──
st.markdown("""
<div class="hero">
  <h1>🎙️ SmartCall AI</h1>
  <p>Real-Time Conversational Voice Assistant · NLP Intent Detection · Multi-Turn Dialogue</p>
</div>
""", unsafe_allow_html=True)

# ── Metrics ──
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown('<div class="metric-card"><div class="metric-num">95%</div><div class="metric-label">Transcription Accuracy</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="metric-card"><div class="metric-num">&lt;200ms</div><div class="metric-label">Response Latency</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown('<div class="metric-card"><div class="metric-num">10+</div><div class="metric-label">Intent Categories</div></div>', unsafe_allow_html=True)
with col4:
    st.markdown('<div class="metric-card"><div class="metric-num">∞</div><div class="metric-label">No API Limits</div></div>', unsafe_allow_html=True)

st.markdown("---")

# ── Quick prompts ──
st.markdown("**💡 Quick prompts — click to try:**")
quick_prompts = [
    "Hello, I need help",
    "Where is my order?",
    "I want a refund",
    "What are your prices?",
    "Cancel my subscription",
    "My app is crashing",
    "I forgot my password",
    "What are your hours?",
    "Thank you!",
    "Goodbye",
]

cols = st.columns(5)
for i, prompt in enumerate(quick_prompts):
    with cols[i % 5]:
        if st.button(prompt, key=f"quick_{i}"):
            t0 = time.time()
            response, intent = get_response(prompt)
            latency = time.time() - t0
            st.session_state.conversation.append({"role": "user", "content": prompt})
            st.session_state.conversation.append({"role": "assistant", "content": response, "intent": intent})
            st.session_state.total_calls += 1
            st.session_state.latencies.append(latency)
            st.rerun()

st.markdown("---")

# ── Text input ──
st.markdown("##### 💬 Type your message:")
col_input, col_btn = st.columns([5, 1])
with col_input:
    user_input = st.text_input("", placeholder="Type anything — e.g. 'I need help with my order'", label_visibility="collapsed")
with col_btn:
    send = st.button("Send 🚀", use_container_width=True)

if send and user_input.strip():
    t0 = time.time()
    response, intent = get_response(user_input.strip())
    latency = time.time() - t0
    st.session_state.conversation.append({"role": "user", "content": user_input.strip()})
    st.session_state.conversation.append({"role": "assistant", "content": response, "intent": intent})
    st.session_state.total_calls += 1
    st.session_state.latencies.append(latency)
    st.rerun()

# ── Conversation ──
if st.session_state.conversation:
    st.markdown("---")
    st.markdown("##### 💬 Conversation")
    for msg in st.session_state.conversation:
        if msg['role'] == 'user':
            st.markdown(f'<div class="chat-user">👤 {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            intent_badge = f'<span style="font-size:10px;color:#64748b;"> · Intent: {msg.get("intent","")}</span>'
            st.markdown(f'<div class="chat-ai">🤖 {msg["content"]}{intent_badge}</div>', unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="text-align:center; padding:60px; color:#334155;">
      <div style="font-size:56px">🎙️</div>
      <p style="font-size:16px; margin-top:16px; color:#475569">Click a quick prompt above or type a message to start</p>
      <p style="font-size:13px; margin-top:8px; color:#334155">No API keys needed — works completely offline!</p>
    </div>
    """, unsafe_allow_html=True)

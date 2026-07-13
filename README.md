# SmartCall AI — Real-Time Conversational Voice Assistant

**Tech Stack:** Python, OpenAI Whisper, ElevenLabs TTS, GPT-4o-mini, Streamlit

## Features
- 🎤 Voice input via microphone recording
- 📝 Whisper STT — 95% transcription accuracy
- 🤖 GPT-4o-mini for intelligent responses
- 🔊 ElevenLabs TTS — 3 voice options
- 💬 Multi-turn conversation memory
- 4 use cases: Customer Support, Sales, Tech Helpdesk, General
- Sub-3s end-to-end latency
- Demo mode (no API keys needed)

## Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
streamlit run app.py

# 3. Add API keys in the sidebar:
#    - OpenAI API Key (for Whisper + GPT)
#    - ElevenLabs API Key (for TTS voice)
```

## API Keys Needed
- **OpenAI:** https://platform.openai.com/api-keys
- **ElevenLabs:** https://elevenlabs.io (free tier available)

## Project Structure
```
smartcall_ai/
├── app.py            # Streamlit app (STT + LLM + TTS pipeline)
├── requirements.txt
└── README.md
```

## Architecture
```
User Voice → Whisper STT → GPT-4o-mini → ElevenLabs TTS → Audio Output
                ↓               ↓
          Transcript        AI Response
```

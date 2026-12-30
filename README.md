# Nova Studio
Voice + text AI chatbot with image generation, built with Python, Streamlit and Groq.

## Features
- Text or microphone input; text and spoken replies
- Image generation with download button
- New chat, clear chat and chat switching
- English and Urdu speech (Urdu uses the gTTS voice)

## Setup (Python 3.9+)
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add your keys
   - Groq: https://console.groq.com/keys
   - Pollinations (Groq does not generate images): https://enter.pollinations.ai
3. `streamlit run app.py`
4. Open http://localhost:8501 and allow microphone access.

## How it works
| Task | Service |
|---|---|
| Chat | Groq `openai/gpt-oss-120b` |
| Speech to text | Groq Whisper Large V3 Turbo |
| Text to speech | Groq Orpheus, gTTS as backup |
| Images | Pollinations |

`app.py` is the interface, `ai.py` holds the API calls, `style.css` is the design.

## Notes
- For the Orpheus voice, you may need to accept the model terms once in the Groq console. Until then the backup voice is used.
- Spoken replies cover the first 600 characters, to save free quota.
- Chats are kept in memory and reset when the page reloads.
- Never upload `.env` to GitHub.

"""All AI calls: chat, speech-to-text, text-to-speech and images."""
import io, os, re, wave
from urllib.parse import quote

import requests
from groq import Groq
from gtts import gTTS

CHAT_MODEL = os.getenv("CHAT_MODEL", "openai/gpt-oss-120b")
STT_MODEL = "whisper-large-v3-turbo"
TTS_MODEL = "canopylabs/orpheus-v1-english"
SYSTEM = ("You are Nova, a friendly, capable assistant. Reply in the user's language. "
          "Be clear and concise. You can't draw in text mode; tell users to switch to Image mode.")


def chat(key, history):
    msgs = [{"role": "system", "content": SYSTEM}]
    msgs += [{"role": m["role"], "content": m["content"]} for m in history[-12:]]
    res = Groq(api_key=key).chat.completions.create(model=CHAT_MODEL, messages=msgs)
    return res.choices[0].message.content


def transcribe(key, audio_bytes):
    res = Groq(api_key=key).audio.transcriptions.create(
        file=("voice.wav", audio_bytes), model=STT_MODEL)
    return res.text.strip()


def _chunks(text, size=195):
    out, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > size and line:
            out.append(line)
            line = ""
        line = f"{line} {word}".strip()[:size]
    return out + ([line] if line else [])


def speak(key, text, voice):
    """Return (audio_bytes, mime). Uses Groq Orpheus, falls back to gTTS."""
    clean = re.sub(r"```.*?```", " code shown on screen. ", text, flags=re.S)
    clean = re.sub(r"[*_#`>|]", "", clean)[:600]
    urdu = bool(re.search(r"[\u0600-\u06FF]", clean))
    if not urdu:
        try:
            client, frames, params = Groq(api_key=key), [], None
            for part in _chunks(clean):
                res = client.audio.speech.create(
                    model=TTS_MODEL, voice=voice, input=part, response_format="wav")
                with wave.open(io.BytesIO(res.read())) as w:
                    params = params or w.getparams()
                    # read in blocks: streamed WAV headers can report a wrong length
                    while block := w.readframes(4096):
                        frames.append(block)
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(params.nchannels)
                w.setsampwidth(params.sampwidth)
                w.setframerate(params.framerate)
                w.writeframes(b"".join(frames))
            return buf.getvalue(), "audio/wav"
        except Exception:
            pass  # quota reached or model not enabled: use the backup voice
    buf = io.BytesIO()
    gTTS(clean, lang="ur" if urdu else "en").write_to_fp(buf)
    return buf.getvalue(), "audio/mp3"


def make_image(key, prompt, size):
    w, h = size
    params = {"width": w, "height": h}
    if os.getenv("IMAGE_MODEL"):
        params["model"] = os.getenv("IMAGE_MODEL")
    res = requests.get(
        f"https://gen.pollinations.ai/image/{quote(prompt, safe='')}",
        params=params, headers={"Authorization": f"Bearer {key}"}, timeout=120)
    res.raise_for_status()
    return res.content, res.headers.get("content-type", "image/jpeg").split(";")[0]

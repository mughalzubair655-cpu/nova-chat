import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import ai

load_dotenv()
st.set_page_config(page_title="Nova Studio", page_icon="✨", layout="centered")
st.markdown(f"<style>{Path(__file__).with_name('style.css').read_text()}</style>",
            unsafe_allow_html=True)

SIZES = {"Square": (1024, 1024), "Landscape": (1344, 768), "Portrait": (768, 1344)}
ss = st.session_state


def new_chat():
    ss.counter += 1
    ss.chats[ss.counter] = []
    ss.current = ss.counter


if "chats" not in ss:
    ss.chats, ss.counter, ss.mic = {}, 0, 0
    new_chat()

with st.sidebar:
    st.markdown("## ✨ Nova Studio")
    st.button("➕ New chat", on_click=new_chat, use_container_width=True, type="primary")
    if st.button("🧹 Clear chat", use_container_width=True):
        ss.chats[ss.current] = []
        st.rerun()
    st.markdown("#### Your chats")
    for cid in reversed(list(ss.chats)):
        msgs = ss.chats[cid]
        name = msgs[0]["content"][:28] if msgs else "New conversation"
        mark = "● " if cid == ss.current else ""
        if st.button(mark + name, key=f"chat{cid}", use_container_width=True):
            ss.current = cid
            st.rerun()
    st.divider()
    speak_on = st.toggle("Voice replies", value=True)
    voice = st.selectbox("Voice", ["hannah", "diana", "autumn", "austin", "daniel", "troy"])
    shape = st.selectbox("Image shape", list(SIZES))
    with st.expander("API keys"):
        groq_key = st.text_input("Groq", os.getenv("GROQ_API_KEY", ""), type="password")
        img_key = st.text_input("Pollinations (images)",
                                os.getenv("POLLINATIONS_API_KEY", ""), type="password")

history = ss.chats[ss.current]

if not history:
    bars = "".join(f"<i style='--n:{n}'></i>" for n in range(28))
    st.markdown(f"<div class='hero'><div class='wave'>{bars}</div>"
                "<h1>Say it, type it, picture it.</h1>"
                "<p>Ask a question with your voice or keyboard, or switch to Image "
                "and describe what you want to see.</p></div>", unsafe_allow_html=True)

for i, m in enumerate(history):
    with st.chat_message(m["role"], avatar="🧑" if m["role"] == "user" else "✨"):
        st.markdown(m["content"])
        if "image" in m:
            st.image(m["image"])
            ext = m["mime"].split("/")[-1].replace("jpeg", "jpg")
            st.download_button("⬇ Download image", m["image"], f"nova-{i}.{ext}",
                               m["mime"], key=f"dl{ss.current}-{i}")
        if "audio" in m:
            st.audio(m["audio"], format=m["audio_mime"], autoplay=m.pop("autoplay", False))

mode = st.radio("Mode", ["💬 Chat", "🎨 Image"], horizontal=True, label_visibility="collapsed")
recording = st.audio_input("Record a voice message", key=f"mic{ss.mic}")
typed = st.chat_input("Type your message, or /image followed by a description")

prompt = typed
if recording and not typed:
    if not groq_key:
        st.warning("Add your Groq API key in the sidebar to use voice.")
    else:
        try:
            with st.spinner("Listening..."):
                prompt = ai.transcribe(groq_key, recording.getvalue())
        except Exception as e:
            st.error(f"Could not transcribe the recording. Try again. ({e})")
        ss.mic += 1  # reset recorder so the same clip is not sent twice

if prompt:
    wants_image = mode.endswith("Image") or prompt.lower().startswith("/image")
    if wants_image and not img_key:
        st.warning("Add your Pollinations API key in the sidebar to create images.")
    elif not wants_image and not groq_key:
        st.warning("Add your Groq API key in the sidebar to chat.")
    else:
        history.append({"role": "user", "content": prompt})
        try:
            with st.spinner("Painting your image..." if wants_image else "Thinking..."):
                if wants_image:
                    desc = prompt[6:].strip() if prompt.lower().startswith("/image") else prompt
                    img, mime = ai.make_image(img_key, desc, SIZES[shape])
                    reply = {"role": "assistant", "content": "Here is your image.",
                             "image": img, "mime": mime}
                else:
                    reply = {"role": "assistant", "content": ai.chat(groq_key, history)}
                    if speak_on:
                        try:
                            reply["audio"], reply["audio_mime"] = ai.speak(
                                groq_key, reply["content"], voice)
                            reply["autoplay"] = True
                        except Exception:
                            st.toast("Voice is unavailable right now. Text reply shown.")
            history.append(reply)
            st.rerun()
        except Exception as e:
            history.pop()
            st.error(f"Request failed. Check your key and limits, then send again. ({e})")

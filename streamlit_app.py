# -*- coding: utf-8 -*-
"""
مساعد جاك - موقع ذكاء اصطناعي عام
==================================
نسخة مفتوحة للكل بدون تسجيل دخول.

1. أي زائر يقدر يكتب على طول.
2. لو حصة Gemini المجانية خلصت بيظهر رد لطيف بدل خطأ.
3. الرسالة بتروح لموديل Gemini من جوجل مع آخر ١٠ رسايل كسياق.

المفاتيح كلها في Streamlit Secrets، ومفيش أي سر في الكود.
"""

import streamlit as st
from google import genai

st.set_page_config(page_title="مساعد جاك", page_icon="🤖")

# ---------- الإعدادات ----------
SYSTEM_PROMPT = (
    "You are a helpful AI assistant on Jack's public website. "
    "Reply in Egyptian Arabic unless the user writes in English. "
    "Keep replies short, friendly and helpful."
)

# الموديلات بالترتيب: لو واحد مشغول بنجرب اللي بعده
MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash"]

st.title("🤖 مساعد جاك")
st.caption("موقع ذكاء اصطناعي مجاني، شغال بموديلات Gemini من جوجل")

# ---------- مفتاح Gemini ----------
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = None

if not api_key:
    st.warning("الموقع لسه بيتظبط. جرب بعد شوية.")
    st.stop()

client = genai.Client(api_key=api_key)


def ask_gemini(history_text: str) -> str:
    """يسأل الموديلات بالترتيب ويرجع أول رد ناجح."""
    last_error = None
    for model_name in MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=history_text,
                config=genai.types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT
                ),
            )
            return response.text
        except Exception as error:
            print(f"model {model_name} failed: {error}")
            last_error = error
    raise last_error


# ---------- الشات ----------
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("اكتب رسالتك هنا...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("بيفكر..."):
            history = "\n".join(
                ("المستخدم: " if m["role"] == "user" else "المساعد: ") + m["content"]
                for m in st.session_state.messages[-10:]
            )
            try:
                reply = ask_gemini(history)
            except Exception as error:
                text = str(error).lower()
                if "429" in text or "quota" in text or "resource_exhausted" in text:
                    reply = "المساعد وصل للحد المجاني بتاع النهارده من جوجل 🙏 جرب تاني بعد شوية أو بكرة."
                else:
                    reply = "السيرفر مشغول شوية دلوقتي 🙏 جرب تاني بعد دقيقة."
            st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})

st.caption("الرسايل بتتعالج بواسطة Gemini من جوجل.")

# -*- coding: utf-8 -*-
"""
مساعد جاك - شات ذكاء اصطناعي على المتصفح
==========================================
تطبيق Streamlit بسيط:
1. المستخدم يكتب رسالة في صندوق الشات.
2. الرسالة بتروح لموديل Gemini من جوجل مع آخر ١٠ رسايل كسياق.
3. رد الموديل بيظهر في الشات.

المفتاح بيتقرأ من Streamlit Secrets ومش موجود في الكود أبداً.
لو الموديل الأساسي مشغول، بنجرب موديلات تانية بالترتيب.
"""

import streamlit as st
from google import genai

# إعداد الصفحة: العنوان اللي يظهر في تاب المتصفح والأيقونة
st.set_page_config(page_title="مساعد جاك", page_icon="🤖")

# شخصية المساعد: عدّل الجمل دي زي ما تحب
SYSTEM_PROMPT = (
    "You are Jack's personal assistant. "
    "Reply in Egyptian Arabic unless the user writes in English. "
    "Keep replies short, friendly and helpful."
)

# الموديلات بالترتيب: لو أول واحد مشغول بنجرب اللي بعده
MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash"]

st.title("🤖 مساعد جاك")
st.caption("مساعد ذكاء اصطناعي شغال بموديل Gemini من جوجل")

# قراءة المفتاح من Secrets (بيتحط في لوحة إعدادات التطبيق، مش في الكود)
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = None

if not api_key:
    st.warning("مفتاح Gemini مش متظبط لسه. ضيف `GEMINI_API_KEY` في إعدادات التطبيق (Secrets).")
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
            # نسجّل الغلط في اللوج ونجرب الموديل اللي بعده
            print(f"model {model_name} failed: {error}")
            last_error = error
    raise last_error


# ذاكرة الشات: بنحتفظ بالرسايل في session_state عشان تفضل ظاهرة
if "messages" not in st.session_state:
    st.session_state.messages = []

# عرض الرسايل القديمة
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# صندوق الكتابة تحت
prompt = st.chat_input("اكتب رسالتك هنا...")
if prompt:
    # رسالة المستخدم
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # رد المساعد
    with st.chat_message("assistant"):
        with st.spinner("بيفكر..."):
            # بنبعت آخر ١٠ رسايل كسياق عشان المساعد يفضل فاكر الكلام
            history = "\n".join(
                ("المستخدم: " if m["role"] == "user" else "المساعد: ") + m["content"]
                for m in st.session_state.messages[-10:]
            )
            try:
                reply = ask_gemini(history)
            except Exception:
                reply = "السيرفر مشغول شوية دلوقتي 🙏 جرب تاني بعد دقيقة."
            st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})

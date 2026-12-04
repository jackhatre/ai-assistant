# -*- coding: utf-8 -*-
"""
مساعد جاك - شات ذكاء اصطناعي على المتصفح
==========================================
تطبيق Streamlit بسيط:
1. المستخدم يكتب رسالة في صندوق الشات.
2. الرسالة بتروح لموديل Gemini من جوجل مع آخر ١٠ رسايل كسياق.
3. رد الموديل بيظهر في الشات.

المفتاح بيتقرأ من Streamlit Secrets ومش موجود في الكود أبداً.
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
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=history,
                config=genai.types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT
                ),
            )
            reply = response.text
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})

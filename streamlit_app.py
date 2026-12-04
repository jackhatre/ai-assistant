# -*- coding: utf-8 -*-
"""
مساعد جاك - موقع ذكاء اصطناعي عام
==================================
النسخة العامة: تسجيل دخول بحساب جوجل + حد يومي لكل مستخدم.

1. الزائر بيسجّل دخوله بحساب جوجل (st.login).
2. كل مستخدم ليه حد رسايل في اليوم عشان محدش يستهلك الحصة كلها.
3. الرسالة بتروح لموديل Gemini من جوجل مع آخر ١٠ رسايل كسياق.

المفاتيح كلها في Streamlit Secrets، ومفيش أي سر في الكود.
"""

import json
from datetime import date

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

# حد الاستخدام اليومي
DAILY_LIMIT_PER_USER = 30      # رسالة لكل مستخدم في اليوم
GLOBAL_DAILY_LIMIT = 900       # رسالة للموقع كله في اليوم
USAGE_FILE = "usage.json"      # ملف العدّاد (بيتصفّر لو التطبيق اتعمله إعادة تشغيل)

NOTICE = (
    "ملحوظة مهمة: الرسايل بتتبعت لخدمة **Gemini من جوجل** عشان تتولّد الردود، "
    "والنسخة المجانية ممكن جوجل تستخدم المحتوى لتحسين خدماتها. "
    "**متكتبش أي معلومات شخصية أو حساسة هنا.**"
)

st.title("🤖 مساعد جاك")
st.caption("موقع ذكاء اصطناعي مجاني، شغال بموديلات Gemini من جوجل")
st.info(NOTICE)

# ---------- مفتاح Gemini ----------
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = None

if not api_key:
    st.warning("الموقع لسه بيتظبط. جرب بعد شوية.")
    st.stop()

client = genai.Client(api_key=api_key)


# ---------- تسجيل الدخول ----------
def auth_configured() -> bool:
    """بنتأكد إن إعدادات الدخول موجودة في Secrets."""
    try:
        return bool(st.secrets["auth"]["client_id"])
    except Exception:
        return False


def logged_in() -> bool:
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


if not auth_configured():
    st.info("التسجيل هيكون بحساب جوجل، ولسه بنكمّل إعداده. جرب بعد شوية 🙏")
    st.stop()

if not logged_in():
    st.markdown("### سجّل دخولك عشان تستخدم المساعد")
    st.markdown("بتحتاج حساب جوجل بس، ومفيش أي بيانات بتتخزن عندنا غير عدد رسايلك اليومي.")
    if st.button("تسجيل الدخول بحساب جوجل"):
        st.login()
    st.stop()

# المستخدم سجّل دخوله
user_email = st.user.email
with st.sidebar:
    st.write(f"👤 {user_email}")
    if st.button("تسجيل الخروج"):
        st.logout()


# ---------- عدّاد الاستخدام اليومي ----------
def load_usage() -> dict:
    try:
        with open(USAGE_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    today = str(date.today())
    if data.get("date") != today:
        data = {"date": today, "users": {}, "total": 0}
    return data


def try_count(email: str):
    """بيعدّ رسالة للمستخدم. بيرجع (مسموح؟, عدد رسايله النهارده)."""
    data = load_usage()
    used = data["users"].get(email, 0)
    if used >= DAILY_LIMIT_PER_USER or data["total"] >= GLOBAL_DAILY_LIMIT:
        return False, used
    data["users"][email] = used + 1
    data["total"] += 1
    try:
        with open(USAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass
    return True, used + 1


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
    allowed, used = try_count(user_email)
    if not allowed:
        st.error(
            f"وصلت للحد اليومي ({DAILY_LIMIT_PER_USER} رسالة). "
            "الحد بيتصفّر كل يوم، تعالى بكرة 🙏"
        )
        st.stop()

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
            except Exception:
                reply = "السيرفر مشغول شوية دلوقتي 🙏 جرب تاني بعد دقيقة."
            st.markdown(reply)
            st.caption(f"رسايلك النهارده: {used} من {DAILY_LIMIT_PER_USER}")
    st.session_state.messages.append({"role": "assistant", "content": reply})

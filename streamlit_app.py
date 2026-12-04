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

import json
import hmac
import uuid
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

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


# ---------- قاعدة البيانات (Supabase) للإحصائيات والإعدادات ----------
def _secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return None


def sb(method, path, body=None, prefer=None):
    """نداء بسيط لـ Supabase. لو فشل بيرجع None والموقع يكمّل عادي."""
    url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_KEY")
    if not url or not key:
        return None
    headers = {"apikey": key, "Authorization": "Bearer " + key,
               "Content-Type": "application/json"}
    if prefer:
        headers["Prefer"] = prefer
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url + "/rest/v1/" + path, data=data,
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=4) as r:
            raw = r.read()
            return json.loads(raw) if raw else []
    except Exception as error:
        print("supabase error:", error)
        return None


@st.cache_data(ttl=20)
def get_flags():
    defaults = {"chat_enabled": "true", "footer_enabled": "true",
                "maintenance_message": "المساعد واقف للصيانة دلوقتي 🙏 جرب بعد شوية."}
    rows = sb("GET", "flags?select=key,value")
    if rows:
        defaults.update({r["key"]: r["value"] for r in rows})
    return defaults


def set_flag(key, value):
    sb("POST", "flags", [{"key": key, "value": value}],
       prefer="resolution=merge-duplicates")
    get_flags.clear()


def track(kind):
    if "sid" not in st.session_state:
        st.session_state.sid = uuid.uuid4().hex
    sb("POST", "rpc/track_" + kind, {"sid": st.session_state.sid})


# ---------- صفحة الأدمن (?admin=1) ----------
def admin_page():
    st.title("🛠️ لوحة التحكم")
    admin_pw = _secret("ADMIN_PASSWORD")
    if not admin_pw:
        st.warning("باسورد الأدمن لسه متضافش.")
        return
    if not st.session_state.get("is_admin"):
        typed = st.text_input("باسورد الأدمن", type="password")
        if typed and hmac.compare_digest(typed.encode(), str(admin_pw).encode()):
            st.session_state.is_admin = True
            st.rerun()
        elif typed:
            st.error("الباسورد غلط.")
        return
    if not (_secret("SUPABASE_URL") and _secret("SUPABASE_KEY")):
        st.error("قاعدة البيانات مش متوصلة.")
        return

    cairo_today = datetime.now(ZoneInfo("Africa/Cairo")).date()
    since = str(cairo_today - timedelta(days=29))
    rows = sb("GET", "daily_stats?select=day,sessions,messages&day=gte." + since + "&order=day.desc") or []
    total = sb("GET", "sessions?select=id", None)
    today = str(cairo_today)
    t = next((r for r in rows if r["day"] == today), {"sessions": 0, "messages": 0})
    c1, c2, c3 = st.columns(3)
    c1.metric("زيارات النهارده", t["sessions"])
    c2.metric("رسايل النهارده", t["messages"])
    c3.metric("إجمالي الزيارات", len(total) if total is not None else "؟")
    st.caption("الزيارة = فتحة جديدة للموقع في متصفح/تبويب. من غير تسجيل دخول مش بنعرف الأشخاص الحقيقيين.")
    if rows:
        st.subheader("آخر 30 يوم")
        st.bar_chart({r["day"]: r["messages"] for r in rows})
        st.dataframe(rows, use_container_width=True)

    st.subheader("المفاتيح")
    flags = get_flags()
    chat_on = st.toggle("الشات شغال", value=flags["chat_enabled"] == "true")
    foot_on = st.toggle("إظهار سطر Gemini تحت الشات", value=flags["footer_enabled"] == "true")
    msg = st.text_input("رسالة الصيانة", value=flags["maintenance_message"])
    if st.button("حفظ"):
        set_flag("chat_enabled", "true" if chat_on else "false")
        set_flag("footer_enabled", "true" if foot_on else "false")
        set_flag("maintenance_message", msg)
        st.success("اتحفظ ✅")
    if st.button("تسجيل خروج الأدمن"):
        st.session_state.is_admin = False
        st.rerun()


if st.query_params.get("admin"):
    admin_page()
    st.stop()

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

flags = get_flags()
if "tracked" not in st.session_state:
    track("session")
    st.session_state.tracked = True
if flags["chat_enabled"] != "true":
    st.info(flags["maintenance_message"])
    st.stop()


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
    track("message")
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

if flags["footer_enabled"] == "true":
    st.caption("الرسايل بتتعالج بواسطة Gemini من جوجل.")

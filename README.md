# مساعد جاك 🤖

شات ذكاء اصطناعي على المتصفح، شغال بموديل Gemini من جوجل ومبني بـ Streamlit.
افتحه من الموبايل أو اللابتوب وكلّمه عادي، بيرد بالمصري إلا لو كتبت إنجليزي.

## التشغيل محلياً

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

المفتاح بيتحط في `.streamlit/secrets.toml` بالشكل ده:

```toml
GEMINI_API_KEY = "المفتاح هنا"
```

## على Streamlit Community Cloud

المفتاح بيتحط في **App settings > Secrets** في لوحة share.streamlit.io،
مش في الريبو أبداً. ملف `.gitignore` متظبط يمنع أي أسرار تتنشر.

## الملفات

- `streamlit_app.py` — التطبيق كله (حوالي ٨٠ سطر، اقراه 👀)
- `requirements.txt` — المكتبات المطلوبة
- `.gitignore` — بيمنع الأسرار تترفع على جيتهب

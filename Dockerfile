# استخدام نسخة بايثون رسمية وخفيفة
FROM python:3.12-slim

# تثبيت الأدوات الأساسية للنظام و Ollama
RUN apt-get update && apt-get install -y curl zstd && rm -rf /var/lib/apt/lists/*

# تحميل وتثبيت Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# إعداد مكان العمل داخل الـ Container
WORKDIR /app

# نسخ ملف المكتبات (اللي أنت لسه مطلعه بـ uv pip freeze)
COPY requirements.txt .

# تثبيت المكتبات (نستخدم pip العادي هنا لأنه الأنسب داخل Docker)
RUN pip install --no-cache-dir -r requirements.txt

# نسخ كل ملفات المشروع للفولدر الحالي داخل الـ Container
COPY . .

# Hugging Face Spaces بتستخدم بورت 7860 بشكل افتراضي
# تأكد إن البورت هو 7860 عشان Hugging Face
EXPOSE 7860

# السكريبت المعدل
CMD sh -c "ollama serve & sleep 10 && ollama run mistral && python main_flask.py"

CMD ["python", "main_flask.py"]

# السكريبت اللي هيشغل الدنيا بالترتيب:
# 1. تشغيل سيرفر Ollama في الخلفية
# 2. الانتظار ثواني لضمان عمل السيرفر
# 3. تحميل الموديل (mistral كمثال، غيره للموديل اللي شغال بيه)
# 4. تشغيل تطبيق Flask
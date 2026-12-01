# بوت يغرد عن ستريمر كيك (مجاني بالكامل)

يفتح صفحة الستريمر بمتصفح، إذا لايف يصوّر الشاشة، Gemini يكتب تغريدة، وينشرها على X.
يشتغل على GitHub Actions بدون سيرفر وبدون رصيد.

## 1) المفاتيح

**Gemini (مجاني):** https://aistudio.google.com/apikey ← Create API key.

**X API:** https://developer.x.com
1. سوِّ تطبيق.
2. User authentication settings ← **Read and Write**.
3. Keys and tokens: API Key، API Key Secret، Access Token، Access Token Secret
   (ولّد Access Token **بعد** تغيير الصلاحية).

## 2) GitHub
- سوِّ مستودع **Public** (مهم: دقايق Actions مجانية بلا حد للمستودعات العامة. مفاتيحك آمنة لأنها في Secrets).
- ارفع كل الملفات (انتبه يرفع مجلد `.github`).

## 3) الإعدادات
في المستودع: Settings ← Secrets and variables ← Actions

**تبويب Secrets** (New repository secret):
`GEMINI_API_KEY` ، `X_API_KEY` ، `X_API_SECRET` ، `X_ACCESS_TOKEN` ، `X_ACCESS_SECRET`

**تبويب Variables:**
- `KICK_CHANNEL` = رابط أو اسم القناة
- `DRY_RUN` = true (للتجربة، بعدها false)

## 4) التشغيل
تبويب **Actions** ← kick-bot ← **Run workflow** للتجربة. شوف الـ log، وإذا التغريدة طلعت حلوة غيّر `DRY_RUN` إلى `false`.
بعدها يشتغل تلقائيًا كل 30 دقيقة (تعدّل الفترة من ملف `.github/workflows/bot.yml`).

## ملاحظات
- GitHub ما يضمن الدقة: أحيانًا يتأخر التشغيل بضع دقايق، وأقل فترة 5 دقايق.
- X API المجاني محدود بعدد التغريدات الشهرية، فخلك على 30 دقيقة.
- ممكن تستخدم Claude بدل Gemini: `LLM_PROVIDER=claude` مع `ANTHROPIC_API_KEY` (مدفوع).
- نسخة Railway للتشغيل المستمر ما زالت تشتغل بنفس الكود (بدون `RUN_ONCE`).

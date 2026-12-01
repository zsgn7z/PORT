# بوت يغرد عن ستريمر كيك

يتابع قناة على كيك، وإذا كانت لايف يفتح الصفحة بمتصفح حقيقي (Playwright) ويصوّر الشاشة، Claude يكتب تغريدة عنها، وينشرها على X.

## 1) المفاتيح

**Claude API:** https://console.anthropic.com ← API Keys ← Create Key (تحتاج تشحن رصيد صغير).

**X API:** https://developer.x.com
1. سوِّ تطبيق (Project + App).
2. من إعدادات التطبيق: User authentication settings ← خلها **Read and Write**.
3. من Keys and tokens جيب 4 أشياء:
   - API Key
   - API Key Secret
   - Access Token
   - Access Token Secret
   (مهم: ولّد Access Token **بعد** ما تغير الصلاحية إلى Read and Write.)

## 2) GitHub
ارفع كل الملفات في مستودع جديد (Private أفضل). لا ترفع ملف `.env` أبدًا.

## 3) Railway
1. New Project ← Deploy from GitHub repo ← اختر المستودع.
2. من تبويب **Variables** أضف:

| الاسم | القيمة |
|---|---|
| KICK_CHANNEL | رابط أو اسم القناة |
| INTERVAL_MINUTES | 5 أو 10 أو 30 |
| MAX_TWEETS_PER_DAY | 30 |
| DRY_RUN | true (للتجربة) |
| ANTHROPIC_API_KEY | مفتاح Claude |
| X_API_KEY | ... |
| X_API_SECRET | ... |
| X_ACCESS_TOKEN | ... |
| X_ACCESS_SECRET | ... |

3. شوف **Logs**. إذا طلعت التغريدات صح، غيّر `DRY_RUN` إلى `false` وبيبدأ ينشر فعليًا.

## ملاحظات
- كل 5 دقايق = حوالي 8,600 تغريدة بالشهر، وهذا فوق حدود X المجانية. الأفضل 30 دقيقة.
- لو تبي تصوير البث بس بدون الشات والصفحة، أضف متغير `SCREENSHOT_MODE=video`.
- أول تشغيل على Railway يطول شوي لأنه يحمّل المتصفح، والبوت يستهلك رام أكثر من النسخة السابقة.
- لتغيير الأسلوب أضف متغير `TWEET_STYLE` بوصف الأسلوب اللي تبيه.

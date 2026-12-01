import os
import re
import time
import base64
import logging
from datetime import datetime, timezone

import requests
import tweepy
from playwright.sync_api import sync_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("kickbot")

# ---------- الإعدادات (كلها من Variables في Railway) ----------
KICK_CHANNEL = os.environ["KICK_CHANNEL"]
INTERVAL_MINUTES = int(os.getenv("INTERVAL_MINUTES", "30"))
MAX_TWEETS_PER_DAY = int(os.getenv("MAX_TWEETS_PER_DAY", "30"))
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")  # gemini (مجاني) أو claude
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
RUN_ONCE = os.getenv("RUN_ONCE", "false").lower() == "true"  # لـ GitHub Actions
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
SCREENSHOT_MODE = os.getenv("SCREENSHOT_MODE", "page")  # page = الصفحة كاملة، video = البث بس

STYLE = os.getenv(
    "TWEET_STYLE",
    "اكتب بلهجة سعودية خفيفة وعفوية، بدون هاشتاقات وبدون إيموجي كثير.",
)

SYSTEM_PROMPT = f"""أنت حساب يغرد عن بث ستريمر على كيك بشكل مباشر.
ستشوف لقطة شاشة من البث الحالي مع عنوان البث. اكتب تغريدة وحدة قصيرة (أقل من 250 حرف) تصف وش قاعد يصير الحين.
{STYLE}
- لا تخترع أشياء ما تشوفها في الصورة.
- لا تكرر نفس صياغة التغريدات السابقة.
- لا تكتب رابط، أنا بضيفه.
- رجّع نص التغريدة فقط بدون أي مقدمة."""


def get_slug(value: str) -> str:
    m = re.search(r"kick\.com/([^/?#\s]+)", value)
    return (m.group(1) if m else value).strip().strip("/")


SLUG = get_slug(KICK_CHANNEL)
CHANNEL_URL = f"https://kick.com/{SLUG}"
IMG_PATH = "/tmp/screen.jpg"



def x_clients():
    ck = os.environ["X_API_KEY"]
    cs = os.environ["X_API_SECRET"]
    at = os.environ["X_ACCESS_TOKEN"]
    ats = os.environ["X_ACCESS_SECRET"]
    api_v1 = tweepy.API(tweepy.OAuth1UserHandler(ck, cs, at, ats))
    client_v2 = tweepy.Client(
        consumer_key=ck, consumer_secret=cs, access_token=at, access_token_secret=ats
    )
    return api_v1, client_v2


def screenshot_stream():
    """يفتح الصفحة بمتصفح حقيقي. يرجّع (title, category) لو لايف، وإلا None."""
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 720},
            locale="ar-SA",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
        )
        page = ctx.new_page()
        try:
            page.goto(CHANNEL_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)

            # نسأل API كيك من داخل المتصفح نفسه (يعدي الحماية)
            data = page.evaluate(
                f"fetch('/api/v2/channels/{SLUG}').then(r => r.json())"
            )
            live = data.get("livestream")
            if not live:
                return None

            title = live.get("session_title", "")
            cats = live.get("categories") or []
            category = cats[0]["name"] if cats else ""

            try:
                page.wait_for_selector("video", timeout=30000)
            except Exception:
                log.warning("ما ظهر عنصر الفيديو، نصوّر على أي حال.")
            page.wait_for_timeout(8000)  # نخلي البث يشتغل ويستقر

            if SCREENSHOT_MODE == "video" and page.locator("video").count():
                page.locator("video").first.screenshot(path=IMG_PATH, type="jpeg", quality=80)
            else:
                page.screenshot(path=IMG_PATH, type="jpeg", quality=80)
            return title, category
        finally:
            browser.close()


recent_tweets = []


def write_tweet(title: str, category: str) -> str:
    with open(IMG_PATH, "rb") as f:
        img_b64 = base64.standard_b64encode(f.read()).decode()

    history = "\n".join(f"- {t}" for t in recent_tweets[-5:]) or "لا يوجد"
    text = (
        f"عنوان البث: {title}\nالقسم: {category}\n\n"
        f"تغريداتك السابقة (لا تكررها):\n{history}"
    )

    if LLM_PROVIDER == "claude":
        import anthropic
        resp = anthropic.Anthropic().messages.create(
            model=CLAUDE_MODEL,
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64", "media_type": "image/jpeg", "data": img_b64}},
                    {"type": "text", "text": text},
                ],
            }],
        )
        out = resp.content[0].text
    else:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            params={"key": os.environ["GEMINI_API_KEY"]},
            json={
                "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"parts": [
                    {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}},
                    {"text": text},
                ]}],
            },
            timeout=60,
        )
        r.raise_for_status()
        out = r.json()["candidates"][0]["content"]["parts"][0]["text"]

    return out.strip().strip('"')[:250]


tweets_today = 0
current_day = datetime.now(timezone.utc).date()


def run_once():
    global tweets_today, current_day

    today = datetime.now(timezone.utc).date()
    if today != current_day:
        current_day, tweets_today = today, 0
    if tweets_today >= MAX_TWEETS_PER_DAY:
        log.info("وصلنا الحد اليومي (%s). تخطي.", MAX_TWEETS_PER_DAY)
        return

    result = screenshot_stream()
    if not result:
        log.info("%s مو لايف الحين.", SLUG)
        return
    title, category = result

    tweet = write_tweet(title, category)
    final_text = f"{tweet}\n\n{CHANNEL_URL}"
    log.info("التغريدة: %s", final_text)

    if DRY_RUN:
        log.info("DRY_RUN شغال: ما تم النشر.")
        return

    api_v1, client_v2 = x_clients()
    media = api_v1.media_upload(IMG_PATH)
    client_v2.create_tweet(text=final_text, media_ids=[media.media_id])
    recent_tweets.append(tweet)
    tweets_today += 1
    log.info("تم النشر. تغريدات اليوم: %s", tweets_today)


if __name__ == "__main__":
    if RUN_ONCE:
        run_once()
        raise SystemExit(0)
    log.info("بدأ البوت على قناة %s كل %s دقيقة", SLUG, INTERVAL_MINUTES)
    while True:
        try:
            run_once()
        except Exception as e:
            log.exception("خطأ: %s", e)
        time.sleep(INTERVAL_MINUTES * 60)

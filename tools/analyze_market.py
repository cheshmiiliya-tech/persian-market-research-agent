import sys
import json
import re
import os
import time
from pathlib import Path
from datetime import date

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent.parent
TMP_DIR = BASE_DIR / ".tmp"
BUSINESS_FILE = TMP_DIR / "business_info.json"
RESEARCH_FILE = TMP_DIR / "raw_research.json"
OUTPUT_FILE = TMP_DIR / "analysis.json"

SYSTEM_PROMPT = """تو یک مشاور ارشد تحقیق بازار ایرانی هستی با ۱۵ سال تجربه در تحلیل بازارهای ایران و منطقه.
وظیفه تو تحلیل دقیق، واقع‌بینانه و کاربردی بازار است.
همیشه به فارسی پاسخ بده.
پاسخت باید یک JSON معتبر باشد که داخل ```json ... ``` قرار گرفته است."""

FALLBACK_ANALYSIS = {
    "executive_summary": "تحلیل بر اساس داده‌های جمع‌آوری‌شده انجام شد.",
    "target_market": {
        "description": "بازار هدف بر اساس اطلاعات ارائه‌شده",
        "estimated_size": "نیاز به تحقیق بیشتر",
        "growth_rate": "نامشخص"
    },
    "competitors": [],
    "opportunities": ["فرصت‌ها نیاز به بررسی دستی دارند"],
    "threats": ["تهدیدات نیاز به بررسی دستی دارند"],
    "swot": {
        "strengths": [],
        "weaknesses": [],
        "opportunities": [],
        "threats": []
    },
    "recommendations": ["توصیه‌ها نیاز به بررسی دستی دارند"]
}


def load_env():
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    if not api_key:
        print("❌ OPENROUTER_API_KEY در فایل .env یافت نشد.")
        print("   از openrouter.ai یک کلید رایگان بگیرید و در .env اضافه کنید.")
        sys.exit(1)
    model = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct:free")
    return api_key, model


def load_inputs():
    if not BUSINESS_FILE.exists():
        print("❌ business_info.json یافت نشد. ابتدا gather_info.py اجرا کنید.")
        sys.exit(1)
    if not RESEARCH_FILE.exists():
        print("❌ raw_research.json یافت نشد. ابتدا search_web.py اجرا کنید.")
        sys.exit(1)
    info = json.loads(BUSINESS_FILE.read_text(encoding="utf-8"))
    research = json.loads(RESEARCH_FILE.read_text(encoding="utf-8"))
    return info, research


def build_sources_text(research: dict, max_chars: int = 3000) -> str:
    lines = []
    for item in research.get("results", []):
        query = item.get("query", "")
        lines.append(f"\n## جستجو: {query}")
        for src in item.get("sources", [])[:4]:
            title = src.get("title", "")
            snippet = src.get("snippet", "")
            url = src.get("url", "")
            lines.append(f"- **{title}**: {snippet} ({url})")
    text = "\n".join(lines)
    return text[:max_chars]


def build_prompt(info: dict, sources_text: str) -> str:
    return f"""اطلاعات کسب‌وکار:
- نام: {info.get('business_name', '')}
- صنعت: {info.get('industry', '')}
- محصول/خدمت: {info.get('main_product', '')}
- بازار هدف: {info.get('target_geography', '')}
- مرحله: {info.get('business_stage', '')}
- رقبای شناخته‌شده: {info.get('known_competitors', 'ذکر نشده')}
- هدف تحقیق: {info.get('research_goal', '')}

داده‌های جمع‌آوری‌شده از وب:
{sources_text}

---

لطفاً یک تحلیل کامل بازار به فارسی انجام بده و نتیجه را دقیقاً در این قالب JSON برگردان:

```json
{{
  "executive_summary": "خلاصه اجرایی ۳ تا ۵ جمله‌ای از وضعیت بازار",
  "target_market": {{
    "description": "توصیف دقیق بازار هدف",
    "estimated_size": "تخمین اندازه بازار",
    "growth_rate": "نرخ رشد تخمینی"
  }},
  "competitors": [
    {{"name": "نام رقیب", "strengths": "نقاط قوت", "weaknesses": "نقاط ضعف", "market_share": "سهم بازار تخمینی"}}
  ],
  "opportunities": ["فرصت ۱", "فرصت ۲", "فرصت ۳"],
  "threats": ["تهدید ۱", "تهدید ۲", "تهدید ۳"],
  "swot": {{
    "strengths": ["قوت ۱", "قوت ۲"],
    "weaknesses": ["ضعف ۱", "ضعف ۲"],
    "opportunities": ["فرصت ۱", "فرصت ۲"],
    "threats": ["تهدید ۱", "تهدید ۲"]
  }},
  "recommendations": ["توصیه ۱", "توصیه ۲", "توصیه ۳", "توصیه ۴", "توصیه ۵"],
  "sources": [{{"title": "عنوان منبع", "url": "آدرس"}}]
}}
```"""


def extract_json(text: str) -> dict:
    match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw_analysis": text, **FALLBACK_ANALYSIS}


FALLBACK_MODELS = [
    "openai/gpt-oss-20b:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "openai/gpt-oss-120b:free",
]


def call_openrouter(api_key: str, model: str, prompt: str) -> str:
    import httpx
    from openai import OpenAI, RateLimitError, NotFoundError

    http_client = httpx.Client(
        proxy="http://127.0.0.1:10808",
        verify=False,
        timeout=90,
    )
    client = OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        http_client=http_client,
    )

    models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]

    for m in models_to_try:
        for attempt in range(2):
            try:
                print(f"  مدل: {m}")
                response = client.chat.completions.create(
                    model=m,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=4096,
                    temperature=0.3,
                )
                return response.choices[0].message.content
            except RateLimitError:
                if attempt == 0:
                    print(f"  ⏳ rate limit — ۲۰ ثانیه صبر...")
                    time.sleep(20)
                else:
                    print(f"  ⚠ {m} rate limited — مدل بعدی...")
                    break
            except NotFoundError:
                print(f"  ⚠ {m} در دسترس نیست — مدل بعدی...")
                break
            except Exception as e:
                print(f"  ⚠ خطا با {m}: {type(e).__name__}")
                break

    raise RuntimeError("هیچ مدل رایگانی در دسترس نیست. لطفاً بعداً دوباره امتحان کنید.")


def main():
    print("=" * 60)
    print("   تحقیق بازار — تحلیل با هوش مصنوعی")
    print("=" * 60)

    api_key, model = load_env()
    info, research = load_inputs()

    print(f"\nکسب‌وکار: {info['business_name']}")
    print(f"مدل: {model}")
    print("\nدر حال تحلیل بازار... (ممکن است ۳۰-۶۰ ثانیه طول بکشد)")

    sources_text = build_sources_text(research)
    prompt = build_prompt(info, sources_text)

    raw_response = call_openrouter(api_key, model, prompt)
    analysis = extract_json(raw_response)

    output = {
        "business_name": info["business_name"],
        "analysis_date": date.today().isoformat(),
        **analysis,
    }

    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n✅ تحلیل کامل شد")
    print(f"   رقبا شناسایی‌شده: {len(analysis.get('competitors', []))}")
    print(f"   فرصت‌ها: {len(analysis.get('opportunities', []))}")
    print(f"   توصیه‌ها: {len(analysis.get('recommendations', []))}")
    print(f"   ذخیره در: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

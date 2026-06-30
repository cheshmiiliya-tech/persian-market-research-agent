import sys
import json
import os
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.stdin.reconfigure(encoding="utf-8")

TMP_DIR = Path(__file__).parent.parent / ".tmp"
OUTPUT_FILE = TMP_DIR / "business_info.json"

QUESTIONS = [
    {
        "key": "business_name",
        "prompt": "۱. نام کسب‌وکار شما چیست؟",
        "required": True,
    },
    {
        "key": "industry",
        "prompt": "۲. در چه صنعت یا حوزه‌ای فعالیت می‌کنید؟ (مثال: فناوری، خرده‌فروشی، غذا و نوشیدنی)",
        "required": True,
    },
    {
        "key": "main_product",
        "prompt": "۳. محصول یا خدمت اصلی شما چیست؟",
        "required": True,
    },
    {
        "key": "target_geography",
        "prompt": "۴. بازار هدف جغرافیایی شما کجاست؟ (مثال: ایران، تهران، خاورمیانه، جهانی)",
        "required": True,
    },
    {
        "key": "business_stage",
        "prompt": "۵. کسب‌وکار شما در چه مرحله‌ای است؟ (استارتاپ / در حال رشد / مستقر)",
        "required": True,
    },
    {
        "key": "known_competitors",
        "prompt": "۶. آیا رقبای شناخته‌شده‌ای دارید؟ (اختیاری — Enter را برای رد کردن فشار دهید)",
        "required": False,
    },
    {
        "key": "research_goal",
        "prompt": "۷. هدف اصلی شما از این تحقیق بازار چیست؟ (مثال: ورود به بازار جدید، بهبود محصول، جذب سرمایه‌گذار)",
        "required": True,
    },
]


def ask(prompt: str, required: bool = True) -> str:
    while True:
        print(f"\n{prompt}")
        answer = input("  ➤ ").strip()
        if answer:
            return answer
        if not required:
            return ""
        print("  ⚠ این فیلد الزامی است. لطفاً پاسخ دهید.")


def collect() -> dict:
    data = {}
    for q in QUESTIONS:
        data[q["key"]] = ask(q["prompt"], q["required"])
    data["collected_at"] = datetime.now().isoformat()
    return data


def save(data: dict) -> None:
    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    print("=" * 60)
    print("   تحقیق بازار — جمع‌آوری اطلاعات کسب‌وکار")
    print("=" * 60)
    print("\nلطفاً به سوالات زیر پاسخ دهید تا گزارش تحقیق بازار شما آماده شود.\n")

    data = collect()
    save(data)

    print(f"\n✅ اطلاعات با موفقیت ذخیره شد: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

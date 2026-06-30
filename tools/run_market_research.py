import sys
import json
import argparse
import subprocess
import logging
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent.parent
TMP_DIR = BASE_DIR / ".tmp"
TOOLS_DIR = Path(__file__).parent
LOG_FILE = TMP_DIR / "run_log.txt"
STATE_FILE = TMP_DIR / "run_state.json"

STEPS = [
    ("gather",  "tools/gather_info.py",    "جمع‌آوری اطلاعات کسب‌وکار"),
    ("search",  "tools/search_web.py",     "جستجوی وب"),
    ("analyze", "tools/analyze_market.py", "تحلیل بازار با هوش مصنوعی"),
    ("pdf",     "tools/generate_pdf.py",   "تولید گزارش PDF"),
    ("upload",  "tools/upload_drive.py",   "آپلود به Google Drive"),
]

STEP_NAMES = [s[0] for s in STEPS]


def setup_logging():
    TMP_DIR.mkdir(exist_ok=True)
    handler = logging.FileHandler(str(LOG_FILE), mode="a", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def print_banner():
    print()
    print("╔" + "═" * 58 + "╗")
    print("║" + "   سیستم تحقیق بازار هوشمند".center(62) + "║")
    print("║" + "   Market Research AI Workflow".center(58) + "║")
    print("╚" + "═" * 58 + "╝")
    print()


def run_step(name: str, script: str, description: str, step_num: int, total: int) -> bool:
    print(f"\n[{step_num}/{total}] ▶ {description}...")
    logging.info(f"Starting step: {name}")

    script_path = BASE_DIR / script

    # مراحل تعاملی: stdin/stdout مستقیم (بدون capture)
    if name == "gather":
        result = subprocess.run([sys.executable, str(script_path)])
    else:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.stdout:
            for line in result.stdout.splitlines():
                if line.strip() and not line.startswith("="):
                    print(f"    {line}")
        if result.returncode != 0:
            logging.error(f"Step {name} failed:\n{result.stderr}")
            if result.stderr:
                print(f"\n  ❌ خطا:\n{result.stderr[:500]}")
            return False

    if result.returncode != 0:
        logging.error(f"Step {name} failed")
        return False

    logging.info(f"Step {name} completed successfully")
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="اجرای کامل workflow تحقیق بازار",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--resume-from",
        choices=STEP_NAMES,
        help="شروع از این مرحله (مراحل قبلی رد می‌شوند)",
        metavar="STEP",
    )
    parser.add_argument(
        "--skip-upload",
        action="store_true",
        help="رد کردن آپلود به Google Drive",
    )
    return parser.parse_args()


def get_active_steps(resume_from, skip_upload: bool):
    steps = STEPS[:]
    if skip_upload:
        steps = [s for s in steps if s[0] != "upload"]
    if resume_from:
        start_idx = STEP_NAMES.index(resume_from)
        steps = [s for s in steps if STEP_NAMES.index(s[0]) >= start_idx]
    return steps


def print_summary(state: dict, start_time: datetime, skip_upload: bool):
    elapsed = (datetime.now() - start_time).seconds
    print()
    print("╔" + "═" * 58 + "╗")
    print("║" + "   نتیجه نهایی".center(62) + "║")
    print("╠" + "═" * 58 + "╣")

    pdf_path_hint = BASE_DIR / "Export" / "last_pdf.txt"
    if pdf_path_hint.exists():
        pdf_path = pdf_path_hint.read_text(encoding="utf-8").strip()
        print(f"║  PDF: {pdf_path[:50]}".ljust(59) + "║")

    manifest_path = BASE_DIR / "Export" / "upload_manifest.json"
    if not skip_upload and manifest_path.exists():
        try:
            entries = json.loads(manifest_path.read_text(encoding="utf-8"))
            if entries:
                link = entries[-1].get("view_link", "")
                print(f"║  Drive: {link[:50]}".ljust(59) + "║")
        except Exception:
            pass

    print(f"║  زمان: {elapsed} ثانیه".ljust(59) + "║")
    print("╚" + "═" * 58 + "╝")
    print()


def main():
    print_banner()
    args = parse_args()
    setup_logging()

    state = load_state()
    active_steps = get_active_steps(args.resume_from, args.skip_upload)

    if args.resume_from:
        print(f"ادامه از مرحله: {args.resume_from}")
    if args.skip_upload:
        print("آپلود Drive غیرفعال است.")

    print(f"تعداد مراحل: {len(active_steps)}")

    start_time = datetime.now()
    logging.info(f"=== Run started at {start_time.isoformat()} ===")

    for i, (name, script, description) in enumerate(active_steps, 1):
        success = run_step(name, script, description, i, len(active_steps))
        if success:
            state[name] = "done"
            save_state(state)
            print(f"    ✅ {description} — کامل شد")
        else:
            state[name] = "failed"
            save_state(state)
            print(f"\n❌ مرحله '{description}' با خطا متوقف شد.")
            print(f"   لاگ کامل در: {LOG_FILE}")
            print(f"   برای ادامه از همین مرحله: python tools/run_market_research.py --resume-from {name}")
            sys.exit(1)

    print_summary(state, start_time, args.skip_upload)
    logging.info("=== Run completed successfully ===")


if __name__ == "__main__":
    main()

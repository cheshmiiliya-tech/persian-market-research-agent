import sys
import json
import threading
import subprocess
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent
TMP_DIR = BASE_DIR / ".tmp"
EXPORT_DIR = BASE_DIR / "Export"
TOOLS_DIR = BASE_DIR / "tools"

from flask import Flask, render_template, request, jsonify, send_file

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

_job = {
    "status": "idle",
    "logs": [],
    "current_step": None,
    "pdf_path": None,
    "pdf_name": None,
    "error": None,
}
_lock = threading.Lock()


def log(msg: str):
    with _lock:
        _job["logs"].append(msg)


def run_tool(script_name: str, label: str):
    script = TOOLS_DIR / f"{script_name}.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        cwd=str(BASE_DIR),
    )
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("==="):
            log(stripped)
    if result.returncode != 0:
        err_lines = [l.strip() for l in result.stderr.splitlines() if l.strip()]
        for l in err_lines[-8:]:
            log(f"⚠ {l}")
        raise RuntimeError(f"خطا در مرحله: {label}")
    log(f"✅ {label} — کامل شد")


def pipeline(info: dict):
    try:
        with _lock:
            _job.update({"status": "running", "logs": [], "current_step": None,
                         "pdf_path": None, "pdf_name": None, "error": None})

        TMP_DIR.mkdir(exist_ok=True)
        (TMP_DIR / "business_info.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        log("✅ اطلاعات کسب‌وکار ذخیره شد")

        with _lock:
            _job["current_step"] = "search"
        log("▶ جستجوی وب با DuckDuckGo شروع شد...")
        run_tool("search_web", "جستجوی وب")

        with _lock:
            _job["current_step"] = "analyze"
        log("▶ ارسال به OpenRouter برای تحلیل هوش مصنوعی...")
        run_tool("analyze_market", "تحلیل بازار")

        with _lock:
            _job["current_step"] = "pdf"
        log("▶ در حال تولید گزارش PDF با برند ایلیا چشمی...")
        run_tool("generate_pdf", "تولید PDF")

        pdfs = sorted(EXPORT_DIR.glob("market_research_*.pdf"),
                      key=lambda f: f.stat().st_mtime, reverse=True)
        if pdfs:
            with _lock:
                _job["pdf_path"] = str(pdfs[0])
                _job["pdf_name"] = pdfs[0].name

        with _lock:
            _job["status"] = "done"
            _job["current_step"] = None
        log("🎉 گزارش آماده است!")

    except Exception as exc:
        log(f"❌ {exc}")
        with _lock:
            _job["status"] = "error"
            _job["error"] = str(exc)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/start", methods=["POST"])
def start():
    with _lock:
        if _job["status"] == "running":
            return jsonify({"ok": False, "error": "یک فرآیند در حال اجراست"}), 409

    info = request.json or {}
    required = ["business_name", "industry", "main_product",
                "target_geography", "business_stage", "research_goal"]
    for field in required:
        if not info.get(field, "").strip():
            return jsonify({"ok": False, "error": f"فیلد اجباری خالی است: {field}"}), 400

    threading.Thread(target=pipeline, args=(info,), daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/status")
def status():
    with _lock:
        return jsonify(dict(_job))


@app.route("/api/download")
def download():
    with _lock:
        pdf_path = _job.get("pdf_path")
    if pdf_path and Path(pdf_path).exists():
        return send_file(pdf_path, as_attachment=True, mimetype="application/pdf")
    return jsonify({"error": "فایل PDF یافت نشد"}), 404


@app.route("/api/reset", methods=["POST"])
def reset():
    with _lock:
        if _job["status"] == "running":
            return jsonify({"ok": False, "error": "فرآیند در حال اجرا است"}), 409
        _job.update({"status": "idle", "logs": [], "current_step": None,
                     "pdf_path": None, "pdf_name": None, "error": None})
    return jsonify({"ok": True})


@app.route("/brand-logo")
def brand_logo():
    path = BASE_DIR / "brand" / "logo.png"
    if path.exists():
        return send_file(str(path), mimetype="image/png")
    return "", 404


if __name__ == "__main__":
    EXPORT_DIR.mkdir(exist_ok=True)
    TMP_DIR.mkdir(exist_ok=True)
    print()
    print("=" * 52)
    print("   سیستم تحقیق بازار — ایلیا چشمی")
    print("   آدرس:  http://localhost:5000")
    print("=" * 52)
    print()
    app.run(host="0.0.0.0", port=5000, debug=False)

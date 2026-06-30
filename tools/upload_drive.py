import sys
import json
import os
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent.parent
EXPORT_DIR = BASE_DIR / "Export"


def load_env():
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
    creds_path = BASE_DIR / creds if not Path(creds).is_absolute() else Path(creds)
    if not creds_path.exists():
        print("❌ فایل credentials.json یافت نشد.")
        print("   راهنما: یک Service Account در Google Cloud Console بسازید،")
        print("   کلید JSON آن را دانلود کنید و به نام credentials.json در root پروژه قرار دهید.")
        print("   سپس Drive API را برای پروژه فعال کنید.")
        sys.exit(1)
    folder_name = os.getenv("DRIVE_FOLDER_NAME", "Market Research Reports")
    return str(creds_path), folder_name


def get_drive_service(creds_path: str):
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    creds = service_account.Credentials.from_service_account_file(
        creds_path,
        scopes=["https://www.googleapis.com/auth/drive"],
    )
    return build("drive", "v3", credentials=creds)


def find_or_create_folder(service, folder_name: str) -> str:
    query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get("files", [])

    if files:
        return files[0]["id"]

    folder_meta = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    folder = service.files().create(body=folder_meta, fields="id").execute()
    print(f"  📁 پوشه '{folder_name}' در Drive ایجاد شد.")
    return folder["id"]


def upload_pdf(service, file_path: Path, folder_id: str) -> dict:
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(file_path), mimetype="application/pdf", resumable=True)
    file_meta = {
        "name": file_path.name,
        "parents": [folder_id],
    }
    uploaded = service.files().create(
        body=file_meta,
        media_body=media,
        fields="id, name, webViewLink",
    ).execute()
    return uploaded


def set_public_permission(service, file_id: str) -> None:
    service.permissions().create(
        fileId=file_id,
        body={"role": "reader", "type": "anyone"},
    ).execute()


def save_manifest(file_name: str, file_id: str, view_link: str) -> None:
    manifest_path = EXPORT_DIR / "upload_manifest.json"
    entries = []
    if manifest_path.exists():
        try:
            entries = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            entries = []

    entries.append({
        "file": file_name,
        "drive_id": file_id,
        "view_link": view_link,
        "uploaded_at": datetime.now().isoformat(),
    })
    manifest_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve_pdf_path(arg) -> Path:
    if arg:
        p = Path(arg)
        if p.exists():
            return p
        print(f"❌ فایل یافت نشد: {arg}")
        sys.exit(1)

    last_pdf_hint = EXPORT_DIR / "last_pdf.txt"
    if last_pdf_hint.exists():
        p = Path(last_pdf_hint.read_text(encoding="utf-8").strip())
        if p.exists():
            return p

    pdfs = sorted(EXPORT_DIR.glob("market_research_*.pdf"), key=lambda f: f.stat().st_mtime, reverse=True)
    if pdfs:
        return pdfs[0]

    print("❌ هیچ فایل PDF برای آپلود یافت نشد.")
    print("   ابتدا generate_pdf.py را اجرا کنید.")
    sys.exit(1)


def main():
    print("=" * 60)
    print("   تحقیق بازار — آپلود به Google Drive")
    print("=" * 60)

    pdf_arg = sys.argv[1] if len(sys.argv) > 1 else None
    pdf_path = resolve_pdf_path(pdf_arg)
    print(f"\nفایل: {pdf_path.name}")

    creds_path, folder_name = load_env()

    print("اتصال به Google Drive...")
    service = get_drive_service(creds_path)

    print(f"جستجو/ایجاد پوشه '{folder_name}'...")
    folder_id = find_or_create_folder(service, folder_name)

    print("در حال آپلود...")
    uploaded = upload_pdf(service, pdf_path, folder_id)
    file_id = uploaded["id"]
    view_link = uploaded.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view")

    print("تنظیم دسترسی عمومی...")
    set_public_permission(service, file_id)

    save_manifest(pdf_path.name, file_id, view_link)

    print(f"\n✅ آپلود موفق!")
    print(f"   لینک مشاهده: {view_link}")
    print(f"   مانیفست در: {EXPORT_DIR / 'upload_manifest.json'}")


if __name__ == "__main__":
    main()

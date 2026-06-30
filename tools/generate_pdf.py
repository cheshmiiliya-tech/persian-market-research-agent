import sys
import json
import re
import os
import urllib.request
from pathlib import Path
from datetime import date

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent.parent
TMP_DIR = BASE_DIR / ".tmp"
EXPORT_DIR = BASE_DIR / "Export"
ASSETS_DIR = Path(__file__).parent / "assets"
BRAND_DIR = BASE_DIR / "brand"
FONT_PATH = ASSETS_DIR / "Vazirmatn-Regular.ttf"
FONT_BOLD_PATH = ASSETS_DIR / "Vazirmatn-Bold.ttf"
LOGO_PATH = BRAND_DIR / "logo.png"

FONT_URLS = {
    "regular": "https://raw.githubusercontent.com/rastikerdar/vazirmatn/master/fonts/ttf/Vazirmatn-Regular.ttf",
    "bold":    "https://raw.githubusercontent.com/rastikerdar/vazirmatn/master/fonts/ttf/Vazirmatn-Bold.ttf",
}
PROXY_HANDLER = urllib.request.ProxyHandler({
    "http":  "http://127.0.0.1:10808",
    "https": "http://127.0.0.1:10808",
})

# ── رنگ‌های برند ایلیا چشمی ──────────────────────────────────────────────────
BRAND_PURPLE      = (0.42, 0.20, 0.78)   # بنفش اصلی برند
BRAND_PURPLE_DARK = (0.28, 0.13, 0.54)   # بنفش تیره (هدرها)
BRAND_PURPLE_LIGHT= (0.60, 0.42, 0.90)   # بنفش روشن (تاکیدها)
WHITE             = (1, 1, 1)
LIGHT_GRAY        = (0.94, 0.94, 0.96)
DARK_GRAY         = (0.20, 0.20, 0.25)
GREEN             = (0.18, 0.65, 0.35)
RED               = (0.78, 0.18, 0.18)

# نگاشت نام‌های قدیمی به رنگ‌های برند (سازگاری)
NAVY = BRAND_PURPLE_DARK
TEAL = BRAND_PURPLE


def ensure_fonts():
    ASSETS_DIR.mkdir(exist_ok=True)
    opener = urllib.request.build_opener(PROXY_HANDLER)
    for name, url in FONT_URLS.items():
        dest = ASSETS_DIR / f"Vazirmatn-{'Regular' if name == 'regular' else 'Bold'}.ttf"
        if not dest.exists():
            print(f"  دانلود فونت Vazirmatn ({name})...")
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with opener.open(req, timeout=30) as r:
                    dest.write_bytes(r.read())
                print(f"  ✅ فونت دانلود شد: {dest.name}")
            except Exception as e:
                print(f"  ⚠ خطا در دانلود فونت: {e}")
                print("  فونت پیش‌فرض استفاده می‌شود.")
                return False
    return True


def reshape_persian(text: str) -> str:
    import arabic_reshaper
    from bidi.algorithm import get_display
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)


def slugify(name: str) -> str:
    name = re.sub(r"[^\w\s-]", "", name, flags=re.UNICODE)
    return re.sub(r"\s+", "_", name.strip())[:40]


def load_inputs():
    bf = TMP_DIR / "business_info.json"
    af = TMP_DIR / "analysis.json"
    if not bf.exists():
        print("❌ business_info.json یافت نشد.")
        sys.exit(1)
    if not af.exists():
        print("❌ analysis.json یافت نشد. ابتدا analyze_market.py اجرا کنید.")
        sys.exit(1)
    return (
        json.loads(bf.read_text(encoding="utf-8")),
        json.loads(af.read_text(encoding="utf-8")),
    )


def register_fonts(has_vazirmatn: bool):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if has_vazirmatn and FONT_PATH.exists():
        pdfmetrics.registerFont(TTFont("Vazirmatn", str(FONT_PATH)))
        if FONT_BOLD_PATH.exists():
            pdfmetrics.registerFont(TTFont("Vazirmatn-Bold", str(FONT_BOLD_PATH)))
        else:
            pdfmetrics.registerFont(TTFont("Vazirmatn-Bold", str(FONT_PATH)))
        return "Vazirmatn", "Vazirmatn-Bold"
    return "Helvetica", "Helvetica-Bold"


def r(text):
    return reshape_persian(text)


def draw_rect(canvas, x, y, w, h, color):
    canvas.setFillColorRGB(*color)
    canvas.rect(x, y, w, h, fill=1, stroke=0)


def draw_text(canvas, text, x, y, font, size, color=DARK_GRAY, align="right"):
    canvas.setFont(font, size)
    canvas.setFillColorRGB(*color)
    if align == "right":
        canvas.drawRightString(x, y, text)
    elif align == "center":
        canvas.drawCentredString(x, y, text)
    else:
        canvas.drawString(x, y, text)


def draw_section_header(canvas, title, y, page_w, font_bold):
    draw_rect(canvas, 40, y - 4, page_w - 80, 28, NAVY)
    draw_text(canvas, r(title), page_w - 50, y + 8, font_bold, 13, WHITE)
    return y - 40


def draw_wrapped_rtl(canvas, text, x_right, y, max_width, font, size, color=DARK_GRAY, line_height=18):
    from reportlab.lib.utils import simpleSplit

    canvas.setFont(font, size)
    canvas.setFillColorRGB(*color)
    reshaped = reshape_persian(text)
    lines = simpleSplit(reshaped, font, size, max_width)
    for line in lines:
        canvas.drawRightString(x_right, y, line)
        y -= line_height
    return y


def build_pdf(info: dict, analysis: dict, output_path: Path, font: str, font_bold: str):
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.pagesizes import A4

    page_w, page_h = A4
    margin = 50
    content_w = page_w - 2 * margin
    right_x = page_w - margin
    today = date.today().strftime("%Y-%m-%d")

    c = rl_canvas.Canvas(str(output_path), pagesize=A4)

    # ── صفحه عنوان ──────────────────────────────────────────────────────────
    # پس‌زمینه بنفش تیره
    draw_rect(c, 0, 0, page_w, page_h, BRAND_PURPLE_DARK)
    # نوار بنفش اصلی (بخش وسط)
    draw_rect(c, 0, page_h * 0.30, page_w, page_h * 0.50, BRAND_PURPLE)

    # لوگو در بالای صفحه
    if LOGO_PATH.exists():
        try:
            logo_w, logo_h = 120, 80
            c.drawImage(
                str(LOGO_PATH),
                (page_w - logo_w) / 2, page_h - 110,
                width=logo_w, height=logo_h,
                preserveAspectRatio=True, mask="auto",
            )
        except Exception:
            pass  # اگر لوگو بارگذاری نشد، متن جایگزین می‌شود
    else:
        draw_text(c, "ILIYA CHESHMI", page_w / 2, page_h - 80, font_bold, 18, WHITE, "center")

    # تگ‌لاین زیر لوگو
    c.setFillColorRGB(*BRAND_PURPLE_LIGHT)
    c.setFont(font, 10)
    c.drawCentredString(page_w / 2, page_h - 120, "Building Intelligent Products")

    # خط جداکننده
    c.setStrokeColorRGB(*BRAND_PURPLE_LIGHT)
    c.setLineWidth(0.5)
    c.line(margin + 40, page_h - 135, page_w - margin - 40, page_h - 135)

    # عنوان و نام کسب‌وکار
    draw_text(c, r("گزارش تحقیق بازار"), page_w / 2, page_h - 170, font_bold, 22, WHITE, "center")
    draw_text(c, r(info.get("business_name", "")), page_w / 2, page_h - 215, font_bold, 30, WHITE, "center")
    draw_text(c, r(info.get("industry", "")), page_w / 2, page_h - 250, font, 14, (0.85, 0.75, 1.0), "center")

    # کارت اطلاعات وسط
    card_y = page_h * 0.32
    draw_rect(c, margin + 20, card_y, content_w - 40, 80, BRAND_PURPLE_DARK)
    c.setFillColorRGB(0.85, 0.80, 1.0)
    c.setFont(font, 11)
    c.drawCentredString(page_w / 2, card_y + 58, r(f"صنعت: {info.get('industry', '')}"))
    c.drawCentredString(page_w / 2, card_y + 38, r(f"بازار هدف: {info.get('target_geography', '')}"))
    c.drawCentredString(page_w / 2, card_y + 18, r(f"تاریخ گزارش: {today}"))

    # فوتر صفحه عنوان
    draw_rect(c, 0, 0, page_w, 50, BRAND_PURPLE_DARK)
    c.setFillColorRGB(0.65, 0.55, 0.85)
    c.setFont(font, 8)
    c.drawCentredString(page_w / 2, 32, "ILIYA CHESHMI  |  Building Intelligent Products")
    c.drawCentredString(page_w / 2, 18, r("محرمانه — فقط برای استفاده داخلی"))

    c.showPage()

    # ── صفحات محتوا ─────────────────────────────────────────────────────────
    def new_page():
        # هدر برند‌دار
        draw_rect(c, 0, page_h - 36, page_w, 36, BRAND_PURPLE_DARK)
        # لوگوی کوچک در هدر
        if LOGO_PATH.exists():
            try:
                c.drawImage(
                    str(LOGO_PATH),
                    margin, page_h - 32,
                    width=48, height=26,
                    preserveAspectRatio=True, mask="auto",
                )
            except Exception:
                c.setFillColorRGB(*BRAND_PURPLE_LIGHT)
                c.setFont(font, 8)
                c.drawString(margin, page_h - 22, "ILIYA CHESHMI")
        else:
            c.setFillColorRGB(*BRAND_PURPLE_LIGHT)
            c.setFont(font, 8)
            c.drawString(margin, page_h - 22, "ILIYA CHESHMI")
        c.setFillColorRGB(*WHITE)
        c.setFont(font, 9)
        c.drawRightString(right_x, page_h - 22, r(f"گزارش تحقیق بازار — {info.get('business_name', '')}"))
        c.setFillColorRGB(*BRAND_PURPLE_LIGHT)
        c.setFont(font, 8)
        c.drawCentredString(page_w / 2, page_h - 22, today)
        # خط زیر هدر
        c.setStrokeColorRGB(*BRAND_PURPLE)
        c.setLineWidth(1)
        c.line(margin, page_h - 37, page_w - margin, page_h - 37)
        return page_h - 65

    def check_page(y, needed=60):
        if y < needed + margin:
            c.showPage()
            return new_page()
        return y

    y = new_page()

    # ۱. خلاصه اجرایی
    y = draw_section_header(c, "خلاصه اجرایی", y, page_w, font_bold)
    summary = analysis.get("executive_summary", "")
    y = draw_wrapped_rtl(c, summary, right_x, y, content_w, font, 11, line_height=20)
    y -= 20

    # ۲. معرفی کسب‌وکار
    y = check_page(y, 120)
    y = draw_section_header(c, "معرفی کسب‌وکار", y, page_w, font_bold)

    rows = [
        ("نام کسب‌وکار", info.get("business_name", "")),
        ("صنعت", info.get("industry", "")),
        ("محصول/خدمت", info.get("main_product", "")),
        ("بازار هدف", info.get("target_geography", "")),
        ("مرحله", info.get("business_stage", "")),
        ("هدف تحقیق", info.get("research_goal", "")),
    ]
    row_h = 24
    for i, (label, value) in enumerate(rows):
        bg = LIGHT_GRAY if i % 2 == 0 else WHITE
        draw_rect(c, margin, y - row_h + 6, content_w, row_h, bg)
        draw_text(c, r(label), right_x - 10, y - 10, font_bold, 10, NAVY)
        draw_text(c, r(value), right_x - 130, y - 10, font, 10)
        y -= row_h
    y -= 15

    # ۳. تحلیل بازار هدف
    y = check_page(y, 100)
    y = draw_section_header(c, "تحلیل بازار هدف", y, page_w, font_bold)
    tm = analysis.get("target_market", {})

    draw_rect(c, margin, y - 65, content_w, 70, LIGHT_GRAY)
    draw_text(c, r("توضیحات:"), right_x - 10, y - 14, font_bold, 10, TEAL)
    y2 = draw_wrapped_rtl(c, tm.get("description", ""), right_x - 10, y - 28, content_w - 20, font, 10, line_height=16)
    draw_text(c, r(f"تخمین اندازه بازار: {tm.get('estimated_size', '-')}"), right_x - 10, y - 52, font, 10, NAVY)
    draw_text(c, r(f"نرخ رشد: {tm.get('growth_rate', '-')}"), right_x - 10, y - 66, font, 10, NAVY)
    y = min(y2, y - 80) - 15

    # ۴. تحلیل رقبا
    y = check_page(y, 100)
    y = draw_section_header(c, "تحلیل رقبا", y, page_w, font_bold)

    competitors = analysis.get("competitors", [])
    if competitors:
        headers = ["نقاط ضعف", "نقاط قوت", "سهم بازار", "نام رقیب"]
        col_w = content_w / len(headers)
        draw_rect(c, margin, y - 22, content_w, 24, TEAL)
        for i, h in enumerate(headers):
            x = right_x - i * col_w - col_w / 2
            draw_text(c, r(h), x, y - 14, font_bold, 9, WHITE, "center")
        y -= 24

        for ci, comp in enumerate(competitors):
            y = check_page(y, 28)
            bg = LIGHT_GRAY if ci % 2 == 0 else WHITE
            draw_rect(c, margin, y - 20, content_w, 22, bg)
            vals = [
                comp.get("weaknesses", ""),
                comp.get("strengths", ""),
                comp.get("market_share", "-"),
                comp.get("name", ""),
            ]
            for i, val in enumerate(vals):
                x = right_x - i * col_w - col_w / 2
                draw_text(c, r(str(val)[:35]), x, y - 14, font, 8, DARK_GRAY, "center")
            y -= 22
        y -= 15
    else:
        draw_text(c, r("اطلاعات رقبا در دسترس نیست"), right_x, y, font, 10)
        y -= 30

    # ۵. فرصت‌های بازار
    y = check_page(y, 80)
    y = draw_section_header(c, "فرصت‌های بازار", y, page_w, font_bold)
    for i, opp in enumerate(analysis.get("opportunities", []), 1):
        y = check_page(y, 30)
        draw_rect(c, margin, y - 18, content_w, 22, LIGHT_GRAY if i % 2 == 0 else WHITE)
        draw_rect(c, right_x - 26, y - 14, 22, 18, GREEN)
        draw_text(c, str(i), right_x - 15, y - 6, font_bold, 9, WHITE, "center")
        y = draw_wrapped_rtl(c, opp, right_x - 32, y - 5, content_w - 40, font, 10, line_height=16)
        y -= 4
    y -= 15

    # ۶. تهدیدات و ریسک‌ها
    y = check_page(y, 80)
    y = draw_section_header(c, "تهدیدات و ریسک‌ها", y, page_w, font_bold)
    for i, threat in enumerate(analysis.get("threats", []), 1):
        y = check_page(y, 30)
        draw_rect(c, margin, y - 18, content_w, 22, LIGHT_GRAY if i % 2 == 0 else WHITE)
        draw_rect(c, right_x - 26, y - 14, 22, 18, RED)
        draw_text(c, str(i), right_x - 15, y - 6, font_bold, 9, WHITE, "center")
        y = draw_wrapped_rtl(c, threat, right_x - 32, y - 5, content_w - 40, font, 10, line_height=16)
        y -= 4
    y -= 15

    # ۷. تحلیل SWOT
    y = check_page(y, 180)
    y = draw_section_header(c, "تحلیل SWOT", y, page_w, font_bold)
    swot = analysis.get("swot", {})
    half_w = content_w / 2 - 5

    def swot_cell(title, items, cx, cy, color):
        draw_rect(c, cx, cy - 110, half_w, 115, color)
        c.setFillColorRGB(*WHITE)
        c.setFont(font_bold, 11)
        c.drawRightString(cx + half_w - 8, cy - 18, r(title))
        c.setFillColorRGB(*DARK_GRAY)
        c.setFont(font, 9)
        item_y = cy - 36
        for item in (items or [])[:4]:
            c.drawRightString(cx + half_w - 8, item_y, r(f"• {item}"))
            item_y -= 16

    swot_cell("نقاط قوت", swot.get("strengths", []), margin, y, (0.18, 0.55, 0.34))
    swot_cell("نقاط ضعف", swot.get("weaknesses", []), margin + half_w + 10, y, (0.78, 0.18, 0.18))
    y -= 125
    swot_cell("فرصت‌ها", swot.get("opportunities", []), margin, y, (0.106, 0.165, 0.290))
    swot_cell("تهدیدها", swot.get("threats", []), margin + half_w + 10, y, (0.55, 0.35, 0.0))
    y -= 130

    # ۸. توصیه‌های استراتژیک
    y = check_page(y, 100)
    y = draw_section_header(c, "توصیه‌های استراتژیک", y, page_w, font_bold)
    for i, rec in enumerate(analysis.get("recommendations", []), 1):
        y = check_page(y, 35)
        draw_rect(c, margin, y - 20, content_w, 24, LIGHT_GRAY if i % 2 == 0 else WHITE)
        draw_rect(c, right_x - 28, y - 18, 24, 22, TEAL)
        draw_text(c, str(i), right_x - 16, y - 8, font_bold, 10, WHITE, "center")
        y = draw_wrapped_rtl(c, rec, right_x - 36, y - 6, content_w - 44, font, 10, line_height=16)
        y -= 6
    y -= 15

    # ۹. منابع
    sources = analysis.get("sources", [])
    if sources:
        y = check_page(y, 60)
        y = draw_section_header(c, "منابع و مراجع", y, page_w, font_bold)
        for i, src in enumerate(sources[:10], 1):
            y = check_page(y, 20)
            title = src.get("title", "")
            url = src.get("url", "")
            draw_text(c, r(f"{i}. {title}"), right_x, y, font, 9, NAVY)
            y -= 14
            if url:
                c.setFillColorRGB(0.3, 0.3, 0.8)
                c.setFont(font, 8)
                c.drawString(margin, y, url[:70])
                y -= 14
        y -= 10

    # ── فوتر نهایی برند ──────────────────────────────────────────────────────
    draw_rect(c, 0, 0, page_w, 42, BRAND_PURPLE_DARK)
    c.setFillColorRGB(*BRAND_PURPLE_LIGHT)
    c.setFont(font, 8)
    c.drawCentredString(page_w / 2, 26, "ILIYA CHESHMI  |  Building Intelligent Products")
    c.setFillColorRGB(0.65, 0.55, 0.85)
    c.drawCentredString(page_w / 2, 12, r(f"© {date.today().year} ایلیا چشمی — گزارش محرمانه تحقیق بازار"))

    c.save()


def main():
    print("=" * 60)
    print("   تحقیق بازار — تولید PDF فارسی")
    print("=" * 60)

    info, analysis = load_inputs()
    EXPORT_DIR.mkdir(exist_ok=True)

    print("\nبررسی فونت‌ها...")
    has_vazirmatn = ensure_fonts()

    print("ثبت فونت‌ها...")
    font, font_bold = register_fonts(has_vazirmatn)

    slug = slugify(info.get("business_name", "report"))
    today = date.today().strftime("%Y%m%d")
    output_path = EXPORT_DIR / f"market_research_{slug}_{today}.pdf"

    print(f"در حال ساخت PDF...")
    build_pdf(info, analysis, output_path, font, font_bold)

    print(f"\n✅ PDF با موفقیت ایجاد شد:")
    print(f"   {output_path}")

    manifest_path = EXPORT_DIR / "last_pdf.txt"
    manifest_path.write_text(str(output_path), encoding="utf-8")


if __name__ == "__main__":
    main()

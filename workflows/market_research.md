# Workflow: تحقیق بازار فارسی

## هدف

تولید یک گزارش حرفه‌ای تحقیق بازار به زبان فارسی در قالب PDF،  
ذخیره آن در پوشه `Export/` و آپلود به Google Drive با لینک قابل اشتراک‌گذاری.

---

## ابزارها و APIها

| ابزار/سرویس | نقش | هزینه |
|---|---|---|
| DuckDuckGo Search | جستجوی اطلاعات بازار | رایگان |
| Groq API | تحلیل بازار با LLM | رایگان |
| ReportLab + arabic-reshaper | تولید PDF فارسی | رایگان |
| Google Drive API | ذخیره ابری | رایگان |

---

## ورودی‌های مورد نیاز

- اطلاعات کسب و کار (جمع‌آوری تعاملی از کاربر)
- `GROQ_API_KEY` در فایل `.env` (از console.groq.com رایگان)
- `GOOGLE_APPLICATION_CREDENTIALS` در فایل `.env` (برای آپلود Drive)

---

## خروجی مورد انتظار

- فایل PDF: `Export/market_research_<نام>_<تاریخ>.pdf`
- لینک Google Drive: در `Export/upload_manifest.json`
- فایل‌های موقت در `.tmp/` (قابل حذف پس از اتمام)

---

## مراحل اجرا

### مرحله ۱: جمع‌آوری اطلاعات (`gather_info.py`)

**ورودی:** پاسخ‌های کاربر از طریق CLI  
**خروجی:** `.tmp/business_info.json`

سوالاتی که از کاربر پرسیده می‌شود:
1. نام کسب‌وکار
2. صنعت / حوزه فعالیت
3. محصول یا خدمت اصلی
4. بازار هدف جغرافیایی (ایران، جهانی، ...)
5. مرحله کسب‌وکار (استارتاپ، در حال رشد، مستقر)
6. رقبای شناخته‌شده (اختیاری)
7. هدف اصلی از تحقیق بازار

**مدیریت خطا:** اگر کاربر سوال الزامی را خالی گذاشت، دوباره بپرس.

---

### مرحله ۲: جستجوی وب (`search_web.py`)

**ورودی:** `.tmp/business_info.json`  
**خروجی:** `.tmp/raw_research.json`

ابزار به صورت خودکار ۶ query تولید می‌کند:
- `بازار {صنعت} ایران`
- `تحلیل رقبا {صنعت}`
- `فرصت‌های کسب‌وکار {صنعت}`
- `{محصول} competitors Iran`
- `{صنعت} market trends 2024`
- `مشتریان هدف {صنعت}`

**مدیریت خطا:**
- `RatelimitException`: کمی صبر کن و دوباره امتحان کن
- `ConnectionError`: اتصال اینترنت را بررسی کن

---

### مرحله ۳: تحلیل با Groq (`analyze_market.py`)

**ورودی:** `.tmp/business_info.json` + `.tmp/raw_research.json`  
**خروجی:** `.tmp/analysis.json`

پرامپت فارسی به مدل `llama-3.1-8b-instant` (یا مدل تنظیم‌شده در `.env`) ارسال می‌شود.

ساختار خروجی JSON مورد انتظار:
```json
{
  "executive_summary": "...",
  "target_market": {"description": "...", "estimated_size": "...", "growth_rate": "..."},
  "competitors": [{"name": "...", "strengths": "...", "weaknesses": "..."}],
  "opportunities": ["...", "..."],
  "threats": ["...", "..."],
  "swot": {"strengths": [...], "weaknesses": [...], "opportunities": [...], "threats": [...]},
  "recommendations": ["...", "...", "..."]
}
```

**مدیریت خطا:**
- `AuthenticationError`: `GROQ_API_KEY` نامعتبر است
- `RateLimitError`: ۳۰ ثانیه صبر کن و دوباره امتحان کن
- اگر JSON استخراج نشد: متن خام را ذخیره کن و ادامه بده

---

### مرحله ۴: تولید PDF (`generate_pdf.py`)

**ورودی:** `.tmp/business_info.json` + `.tmp/analysis.json`  
**خروجی:** `Export/market_research_<slug>_<YYYYMMDD>.pdf`

بخش‌های گزارش PDF:
1. صفحه عنوان (نام کسب‌وکار، تاریخ، حوزه فعالیت)
2. خلاصه اجرایی
3. معرفی کسب‌وکار (جدول اطلاعات کلیدی)
4. تحلیل بازار هدف
5. تحلیل رقبا (جدول)
6. فرصت‌های بازار (لیست شماره‌دار)
7. تهدیدات و ریسک‌ها
8. تحلیل SWOT (جدول ۲×۲)
9. توصیه‌های استراتژیک
10. منابع و مراجع

**مدیریت خطا:**
- فونت پیدا نشد: فونت Vazirmatn را خودکار دانلود می‌کند

---

### مرحله ۵: آپلود به Google Drive (`upload_drive.py`)

**ورودی:** مسیر PDF + `GOOGLE_APPLICATION_CREDENTIALS`  
**خروجی:** لینک Drive در stdout + `Export/upload_manifest.json`

- پوشه "Market Research Reports" در Drive می‌سازد (اگر نباشد)
- مجوز `reader/anyone` برای لینک قابل اشتراک‌گذاری
- manifest را به‌روز می‌کند

**مدیریت خطا:**
- `credentials.json` یافت نشد: راهنمای Service Account را نمایش بده
- خطای دسترسی Drive: درخواست اجازه از مدیر سرویس اکانت

---

## اجرا

### اجرای کامل
```powershell
python tools/run_market_research.py
```

### شروع از مرحله خاص (پس از رفع خطا)
```powershell
python tools/run_market_research.py --resume-from analyze
python tools/run_market_research.py --resume-from pdf
```

### بدون آپلود Drive
```powershell
python tools/run_market_research.py --skip-upload
```

### تست هر ابزار به تنهایی
```powershell
python tools/gather_info.py
python tools/search_web.py
python tools/analyze_market.py
python tools/generate_pdf.py
python tools/upload_drive.py
```

---

## نکات مهم

- فایل‌های `.tmp/` موقت هستند و پس از تأیید موفقیت می‌توان آن‌ها را حذف کرد
- با `--resume-from` می‌توان از هر مرحله‌ای شروع کرد تا APIها دوباره فراخوانی نشوند
- مدل Groq از طریق `GROQ_MODEL` در `.env` قابل تغییر است
- لاگ کامل هر اجرا در `.tmp/run_log.txt` ذخیره می‌شود

---

## تاریخچه تغییرات

| تاریخ | تغییر |
|---|---|
| ۱۴۰۵/۰۳/۳۱ | ایجاد اولیه workflow |

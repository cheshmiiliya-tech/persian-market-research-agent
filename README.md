# 📊 Persian Market Research Agent
### سیستم هوشمند تحقیق بازار فارسی

<div dir="rtl">

**یک Agent هوش مصنوعی که اطلاعات کسب‌وکار شما را می‌گیرد، بازار را تحلیل می‌کند و یک گزارش PDF حرفه‌ای فارسی تولید می‌کند — کاملاً رایگان.**

</div>

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Cost](https://img.shields.io/badge/API%20Cost-Free-brightgreen)
![Lang](https://img.shields.io/badge/Report%20Language-Persian%20%2F%20فارسی-orange)

---

## ✨ What It Does

1. **Collects** business information via interactive Persian Q&A
2. **Searches** the web for market data (DuckDuckGo + Wikipedia)
3. **Analyzes** competitors, market size, opportunities & threats using free LLMs
4. **Generates** a professional RTL Persian PDF report with brand identity
5. **Uploads** to Google Drive with a shareable link *(optional)*

---

## 🏗️ Architecture — WAT Framework

This project is built on the **WAT (Workflows · Agents · Tools)** pattern:

```
┌─────────────────────────────────────────────────────┐
│                    WORKFLOWS                         │
│         workflows/market_research.md                 │
│   (What to do, in what order, with what inputs)     │
└──────────────────────┬──────────────────────────────┘
                       │ orchestrates
┌──────────────────────▼──────────────────────────────┐
│                      AGENT                           │
│              tools/run_market_research.py            │
│   (Decides, sequences, handles errors, retries)     │
└──────────────────────┬──────────────────────────────┘
                       │ calls
┌──────────────────────▼──────────────────────────────┐
│                      TOOLS                           │
│  gather_info.py  →  search_web.py  →                │
│  analyze_market.py  →  generate_pdf.py  →           │
│  upload_drive.py                                     │
│  (Deterministic, testable, single-purpose)          │
└─────────────────────────────────────────────────────┘
```

> **Why WAT?** Separating *orchestration* (agent) from *execution* (tools) makes each component independently testable and the overall system far more reliable.

---

## 🆓 100% Free APIs

| Service | Purpose | Cost |
|---------|---------|------|
| [OpenRouter](https://openrouter.ai) | LLM Analysis (GPT-4o, Llama, etc.) | Free tier |
| DuckDuckGo Search | Web search | No key needed |
| Wikipedia API | Market context | No key needed |
| ReportLab | PDF generation | Open source |
| Google Drive | Cloud storage | Free (optional) |

---

## 📄 Sample Report Sections

The generated PDF includes:

| Section | Content |
|---------|---------|
| خلاصه اجرایی | Executive Summary (3–5 sentences) |
| بازار هدف | Target market size & growth rate |
| تحلیل رقبا | Competitor table with strengths/weaknesses |
| فرصت‌ها | Market opportunities list |
| تهدیدات | Risks & threats |
| SWOT | 2×2 SWOT grid |
| توصیه‌ها | 5 strategic recommendations |
| منابع | Sources & references |

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/persian-market-research-agent
cd persian-market-research-agent
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your free OpenRouter API key
# Get one at: https://openrouter.ai/keys
```

### 3. Run

```bash
python tools/run_market_research.py --skip-upload
```

The agent will ask you 7 questions in Persian, then generate the report automatically.

---

## 📁 Project Structure

```
├── tools/
│   ├── gather_info.py        # Interactive Persian Q&A CLI
│   ├── search_web.py         # DuckDuckGo + Wikipedia search
│   ├── analyze_market.py     # LLM market analysis via OpenRouter
│   ├── generate_pdf.py       # RTL Persian PDF with ReportLab
│   ├── upload_drive.py       # Google Drive upload
│   └── run_market_research.py # Main orchestrator / Agent
│
├── workflows/
│   └── market_research.md    # WAT workflow definition (Persian)
│
├── brand/
│   ├── logo.png              # Brand logo
│   └── brand_config.json     # Colors, fonts, brand identity
│
├── Export/                   # Generated PDF reports go here
├── .env.example              # Environment variables template
└── requirements.txt
```

---

## 🔧 Advanced Usage

```bash
# Resume from a specific step (saves API calls on retry)
python tools/run_market_research.py --resume-from analyze
python tools/run_market_research.py --resume-from pdf

# Run individual tools
python tools/gather_info.py
python tools/search_web.py
python tools/analyze_market.py
python tools/generate_pdf.py
```

---

## 🌐 RTL Persian PDF — Technical Notes

Generating correct right-to-left Persian PDFs in Python requires:

```python
# 1. Reshape Arabic/Persian letter forms
import arabic_reshaper
reshaped = arabic_reshaper.reshape(text)

# 2. Apply BiDi algorithm for correct display order
from bidi.algorithm import get_display
display_text = get_display(reshaped)

# 3. Render with a Persian font (Vazirmatn — auto-downloaded)
canvas.drawRightString(x, y, display_text)
```

This approach uses **ReportLab** (pure Python, no system dependencies) instead of WeasyPrint/wkhtmltopdf which require native GTK3 or Qt binaries — making it Windows-compatible out of the box.

---

## 📦 Requirements

- Python 3.8+
- Internet connection (for LLM API + web search)
- Free [OpenRouter](https://openrouter.ai) API key

**Optional for Drive upload:**
- Google Cloud project with Drive API enabled
- Service account JSON key (`credentials.json`)

---

## 🤝 Contributing

PRs welcome. Key areas for improvement:
- [ ] Telegram Bot interface for agent interaction
- [ ] n8n workflow integration
- [ ] More LLM providers (Groq, Ollama for local)
- [ ] English report output option
- [ ] Scheduled / automated report generation

---

## 📝 License

MIT — free to use, modify, and distribute.

---

<div dir="rtl">

## درباره معماری WAT

این پروژه از الگوی **WAT (Workflows · Agents · Tools)** استفاده می‌کند:

- **Workflows:** فایل‌های Markdown که هدف، ورودی، خروجی و ترتیب مراحل را تعریف می‌کنند
- **Agent:** لایه تصمیم‌گیری که Workflow را می‌خواند، ابزارها را به ترتیب اجرا می‌کند و خطاها را مدیریت می‌کند
- **Tools:** اسکریپت‌های Python قابل تست که هر کدام یک کار مشخص انجام می‌دهند

این تفکیک باعث می‌شود سیستم در طول زمان قابل اعتمادتر و توسعه‌پذیرتر باشد.

</div>

---

Built with ❤️ by [Iliya Cheshmi](https://github.com/YOUR_USERNAME) · *Building Intelligent Products*

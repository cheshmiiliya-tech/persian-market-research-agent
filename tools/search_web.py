import sys
import json
import time
import re
import random
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path
from datetime import date

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).parent.parent
TMP_DIR = BASE_DIR / ".tmp"
INPUT_FILE = TMP_DIR / "business_info.json"
OUTPUT_FILE = TMP_DIR / "raw_research.json"

# پروکسی V2Ray برای urllib
PROXY_URL = "http://127.0.0.1:10808"
WIKI_UA = "MarketResearchTool/1.0 (IliyaCheshmi; academic-research)"


def load_business_info():
    if not INPUT_FILE.exists():
        print("❌ فایل business_info.json یافت نشد.")
        sys.exit(1)
    return json.loads(INPUT_FILE.read_text(encoding="utf-8"))


def build_queries(info):
    industry  = info.get("industry", "")
    product   = info.get("main_product", "")
    geography = info.get("target_geography", "ایران")
    competitors = info.get("known_competitors", "")

    queries = [
        (f"بازار {industry} {geography}",      "fa"),
        (f"تحلیل رقبا {industry} {geography}", "fa"),
        (f"فرصت‌های کسب‌وکار {industry}",      "fa"),
        (f"{industry} market {geography}",      "en"),
        (f"{product} industry trends",          "en"),
        (f"{industry} Iran market size",        "en"),
    ]
    if competitors:
        queries.append((f"{competitors}", "fa"))
    return queries


def _urllib_get(url: str) -> dict:
    """GET با پروکسی V2Ray از طریق urllib — بدون تداخل با system proxy."""
    proxy_handler = urllib.request.ProxyHandler({
        "http":  PROXY_URL,
        "https": PROXY_URL,
    })
    opener = urllib.request.build_opener(proxy_handler)
    req = urllib.request.Request(url, headers={"User-Agent": WIKI_UA})
    with opener.open(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_wikipedia(query: str, lang: str = "fa"):
    params = urllib.parse.urlencode({
        "action":  "query",
        "list":    "search",
        "srsearch": query,
        "format":  "json",
        "srlimit": 5,
        "utf8":    1,
    })
    url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
    try:
        data = _urllib_get(url)
        items = data.get("query", {}).get("search", [])
        results = []
        for item in items:
            snippet = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
            title   = item.get("title", "")
            results.append({
                "title":   title,
                "snippet": snippet,
                "url":     f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}",
            })
        return results
    except Exception as e:
        print(f"  ⚠ Wikipedia ({lang}): {type(e).__name__}")
        return []


def search_duckduckgo(query: str):
    try:
        from duckduckgo_search import DDGS
        time.sleep(random.uniform(1.5, 2.5))
        with DDGS(timeout=20) as ddgs:
            results = []
            for r in ddgs.text(query, max_results=6):
                results.append({
                    "title":   r.get("title", ""),
                    "snippet": r.get("body", ""),
                    "url":     r.get("href", ""),
                })
            return results
    except Exception:
        return []


def search(query: str, lang: str = "fa"):
    # ابتدا DuckDuckGo، سپس Wikipedia
    results = search_duckduckgo(query)
    if results:
        return results

    fa_results = search_wikipedia(query, lang="fa")
    en_results = search_wikipedia(query, lang="en") if lang == "en" else []
    combined = fa_results + en_results

    if combined:
        print(f"  ℹ Wikipedia: {len(combined)} نتیجه")
    return combined


def main():
    print("=" * 60)
    print("   تحقیق بازار — جستجوی وب")
    print("=" * 60)

    info = load_business_info()
    queries = build_queries(info)

    print(f"\nکسب‌وکار: {info['business_name']}")
    print(f"تعداد جستجوها: {len(queries)}\n")

    all_results = []
    total_sources = 0

    for i, (query, lang) in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] {query}")
        sources = search(query, lang)
        all_results.append({"query": query, "sources": sources})
        total_sources += len(sources)
        print(f"       {len(sources)} نتیجه")
        if i < len(queries):
            time.sleep(random.uniform(1.5, 3.0))

    output = {
        "business_name": info["business_name"],
        "search_date":   date.today().isoformat(),
        "queries_run":   len(queries),
        "results":       all_results,
    }

    TMP_DIR.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if total_sources == 0:
        print("\n⚠ داده وب دریافت نشد — تحلیل AI از دانش داخلی استفاده می‌کند.")
    else:
        print(f"\n✅ {total_sources} منبع جمع‌آوری شد")
    print(f"   ذخیره در: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

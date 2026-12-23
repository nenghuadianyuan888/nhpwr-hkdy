# -*- coding: utf-8 -*-
"""采集 jinfeipower.com：下载全部页面与素材，提取结构化数据。"""
import os, re, json, time, html, urllib.request, urllib.parse, concurrent.futures as cf
from bs4 import BeautifulSoup

BASE = "https://www.jinfeipower.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
DATA = os.path.join(ROOT, "data")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
os.makedirs(RAW, exist_ok=True); os.makedirs(DATA, exist_ok=True)

def fetch(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read()
                return body if binary else body.decode("utf-8", errors="replace")
        except Exception as e:
            if attempt == 1:
                return None
            time.sleep(1.5)
    return None

def url_path(u):
    p = urllib.parse.urlparse(u).path
    if p in ("", "/"):
        return "/index.html"
    return p if p.endswith(".html") else p.rstrip("/") + ".html"

# 1. 解析 sitemap
sm = open(os.path.join(ROOT, "sitemaps.xml"), encoding="utf-8").read()
urls = re.findall(r"<loc>(.*?)</loc>", sm)
urls = [u.replace("http://www.jinfeipower.com", BASE) for u in urls]
urls = list(dict.fromkeys(urls))
print(f"sitemap urls: {len(urls)}")

def save_page(u):
    path = url_path(u)
    htmltext = fetch(u)
    if htmltext is None:
        return path, 0, None
    fp = os.path.join(RAW, path.lstrip("/"))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(htmltext)
    return path, 1, htmltext

pages = {}
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for path, ok, txt in ex.map(save_page, urls):
        pages[path] = {"status": ok, "html": txt}
        if ok:
            print("OK ", path)
        else:
            print("FAIL", path)

# 2. 收集并下载素材
asset_set = set()
ASSET_PREFIX = ("/Statics/", "/Wscms/", "/Uploads/", "/uploads/", "/images/")
for path, rec in pages.items():
    if not rec["html"]:
        continue
    for m in re.findall(r'(?:src|href)="([^"]+)"', rec["html"]):
        if m.startswith(ASSET_PREFIX):
            asset_set.add(m)
    for m in re.findall(r"url\(([^)]+)\)", rec["html"]):
        m = m.strip("'\" ")
        if m.startswith(ASSET_PREFIX):
            asset_set.add(m)
# 首页里的 banner 等也覆盖
print(f"assets: {len(asset_set)}")

def save_asset(a):
    ap = a.lstrip("/")
    fp = os.path.join(RAW, ap)
    if os.path.exists(fp) and os.path.getsize(fp) > 0:
        return a, 1
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    body = fetch(BASE + a, binary=True)
    if body is None:
        return a, 0
    open(fp, "wb").write(body)
    return a, 1

ok_a = 0
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for a, ok in ex.map(save_asset, asset_set):
        ok_a += ok
print(f"assets downloaded: {ok_a}/{len(asset_set)}")

# 3. 解析结构化数据
def clean(t):
    return re.sub(r"\s+", " ", html.unescape(t or "")).strip()

records = {}
nav_cats = {}  # slug(path) -> name
home = pages.get("/index.html", {}).get("html")
if home:
    soup = BeautifulSoup(home, "lxml")
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        name = clean(a.get_text())
        if href.startswith("/") and href.endswith(".html") and name:
            nav_cats.setdefault(href, name)

for path, rec in pages.items():
    if not rec["html"]:
        continue
    soup = BeautifulSoup(rec["html"], "lxml")
    title = clean(soup.title.string if soup.title else "")
    kw = clean(soup.find("meta", {"name": "keywords"})["content"]) if soup.find("meta", {"name": "keywords"}) else ""
    desc = clean(soup.find("meta", {"name": "description"})["content"]) if soup.find("meta", {"name": "description"}) else ""
    crumb = [clean(a.get_text()) for a in soup.select(".mbx_nav a")]
    h1 = soup.select_one(".show_right h1, .show_news h1")
    date = ""
    ft = soup.select_one(".fb_time")
    if ft:
        dm = re.search(r"(\d{4}-\d{2}-\d{2})", ft.get_text())
        date = dm.group(1) if dm else ""
    body_html = ""
    if soup.select_one(".show_right"):
        body_html = str(soup.select_one(".show_right"))
    elif soup.select_one(".show_news"):
        body_html = str(soup.select_one(".show_news"))
    elif soup.select_one(".ny_right.pro_right"):
        body_html = str(soup.select_one(".ny_right.pro_right"))
    records[path] = {
        "title": title, "kw": kw, "desc": desc, "crumb": crumb,
        "h1": clean(h1.get_text()) if h1 else "", "date": date,
        "body_html": body_html,
    }

json.dump({"nav": nav_cats, "records": records},
          open(os.path.join(DATA, "extracted.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"records: {len(records)}")

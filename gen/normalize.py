# -*- coding: utf-8 -*-
"""从 raw 镜像提取结构化数据：分类、产品、资讯、静态页。"""
import os, re, json, html, urllib.parse
from bs4 import BeautifulSoup
import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
DATA = os.path.join(ROOT, "data")

def read_raw(path):
    fp = os.path.join(RAW, path.lstrip("/"))
    if not os.path.exists(fp):
        return None
    return open(fp, encoding="utf-8").read()

def clean(t):
    return re.sub(r"\s+", " ", html.unescape(t or "")).strip()

def asset_local(src):
    """源站素材路径 -> 站点本地路径。"""
    if not src or src.startswith("data:"):
        return src
    src = urllib.parse.unquote(src)
    if src.startswith("http://www.jinfeipower.com") or src.startswith("http://jinfeipower.com"):
        src = urllib.parse.urlparse(src).path
    if src.startswith("/Wscms/Uploads/"):
        return "/assets/uploads/" + src[len("/Wscms/Uploads/"):]
    if src.startswith("/Uploads/") or src.startswith("/uploads/"):
        return "/assets/uploads/" + src.lstrip("/Uploads/")
    if src.startswith("/Statics/"):
        return "/assets/statics/" + src[len("/Statics/"):]
    return src

def extract_imgs(soup):
    out = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src and not src.startswith(("data:", "http://static-s", "http://mz-style")):
            out.append(asset_local(src))
    return list(dict.fromkeys(out))

def parse_product(path, soup, rec):
    h1 = soup.select_one(".show_right h1")
    title = clean(h1.get_text()) if h1 else clean(soup.title.string if soup.title else "")
    date = ""
    ft = soup.select_one(".fb_time")
    if ft:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", ft.get_text())
        date = m.group(1) if m else ""
    imgs, sections = [], []
    intro = soup.select_one(".pro_intro")
    if intro:
        imgs += extract_imgs(intro)
    for sec in soup.select(".tedian"):
        t = clean(sec.select_one(".td_tit").get_text()) if sec.select_one(".td_tit") else ""
        con = sec.select_one(".td_con")
        if con:
            imgs += extract_imgs(con)
            sections.append({"title": t, "html": str(con)})
    body_parts = []
    if intro:
        body_parts.append(str(intro))
    for sec in sections:
        body_parts.append(f'<div class="spec-block"><h3>{sec["title"]}</h3>{sec["html"]}</div>')
    body_html = "\n".join(body_parts)
    return {
        "id": os.path.splitext(os.path.basename(path))[0],
        "path": path,
        "cat": path.strip("/").split("/")[0],
        "title": title,
        "date": date,
        "imgs": list(dict.fromkeys(imgs)),
        "body_html": body_html,
        "kw": rec.get("kw", ""),
        "desc": rec.get("desc", ""),
    }

def parse_news(path, soup, rec):
    h1 = soup.select_one(".show_news h1")
    title = clean(h1.get_text()) if h1 else clean(soup.title.string if soup.title else "")
    date = ""
    ft = soup.select_one(".fb_time")
    if ft:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", ft.get_text())
        date = m.group(1) if m else ""
    con = soup.select_one(".show_con")
    imgs = extract_imgs(con) if con else []
    body_html = str(con) if con else ""
    sec = path.strip("/").split("/")[0]
    return {
        "id": os.path.splitext(os.path.basename(path))[0],
        "path": path,
        "section": sec,
        "title": title,
        "date": date,
        "imgs": imgs,
        "body_html": body_html,
        "kw": rec.get("kw", ""),
        "desc": rec.get("desc", ""),
    }

def main():
    extracted = json.load(open(os.path.join(DATA, "extracted.json"), encoding="utf-8"))
    records = extracted["records"]
    products, news, list_pages = [], [], {}
    static = {}

    for path, rec in records.items():
        if path == "/index.html":
            continue
        htmltext = read_raw(path)
        if not htmltext:
            continue
        soup = BeautifulSoup(htmltext, "lxml")
        parts = path.strip("/").split("/")
        if parts[0] in ("xwzx", "cpzs", "qyfc") and len(parts) == 3:
            news.append(parse_news(path, soup, rec))
        elif re.match(r"^/[A-Za-z0-9]+/\d+/\d+\.html$", path):
            products.append(parse_product(path, soup, rec))
        elif len(parts) == 2:
            # 分类列表页：提取卡片标题/图
            cards = []
            for dl in soup.select(".pro_right dl"):
                a = dl.find("a")
                if not a:
                    continue
                dd = dl.select_one("dd")
                img = dl.select_one("dt img")
                cards.append({
                    "href": a.get("href"),
                    "title": clean(dd.get_text()) if dd else "",
                    "img": asset_local(img.get("src")) if img and img.get("src") else "",
                })
            list_pages[parts[0] + "/" + parts[1]] = cards
        else:
            static[path] = {"title": clean(soup.title.string if soup.title else ""),
                            "desc": rec.get("desc", "")}

    # 分类汇总：由产品反推 + 列表页
    cats = {}
    for p in products:
        cats.setdefault(p["cat"], []).append(p)
    for n in news:
        pass

    products.sort(key=lambda x: x["id"])
    news.sort(key=lambda x: x["id"], reverse=True)

    data = {"products": products, "news": news, "list_pages": list_pages,
            "static": static, "categories": sorted(cats.keys())}
    json.dump(data, open(os.path.join(DATA, "site_data.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"products={len(products)} news={len(news)} cats={len(cats)} list_pages={len(list_pages)}")

if __name__ == "__main__":
    main()

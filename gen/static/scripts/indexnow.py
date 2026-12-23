#!/usr/bin/env python3
"""IndexNow 主动推送（Bing / Yandex / Seznam / Naver 等）。
读取 sitemap 批量提交；用法：python3 scripts/indexnow.py [--dry] [--only-new]
"""
import os, re, sys, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "hkdy.nhpwr.com"
KEY = "ba6036a3f7f843879bb61e0f9a3cee48"

def sitemap_urls():
    urls = []
    for dirpath, _, filenames in os.walk(ROOT):
        for fn in filenames:
            if fn.startswith("sitemap") and fn.endswith(".xml"):
                txt = open(os.path.join(dirpath, fn), encoding="utf-8").read()
                urls += re.findall(r"<loc>(.*?)</loc>", txt)
    return [u for u in dict.fromkeys(urls) if not u.endswith(".xml")]

def new_urls():
    out = []
    for fn in ("new-urls.txt",):
        fp = os.path.join(ROOT, fn)
        if os.path.isfile(fp):
            out += [u.strip() for u in open(fp, encoding="utf-8") if u.strip()]
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def main():
    urls = new_urls() if "--only-new" in sys.argv else sitemap_urls()
    print(f"{HOST}: {len(urls)} URLs")
    if "--dry" in sys.argv:
        print("\n".join(urls[:5])); return
    for i in range(0, len(urls), 5000):
        batch = urls[i:i + 5000]
        body = json.dumps({"host": HOST, "key": KEY,
                           "keyLocation": f"https://{HOST}/{KEY}.txt",
                           "urlList": batch}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                     headers={"Content-Type": "application/json; charset=utf-8",
                                              "User-Agent": "nhpwr-indexnow/1.0 (+https://hkdy.nhpwr.com)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print("batch", i // 5000 + 1, r.status, len(batch))
        except Exception as e:
            print("batch", i // 5000 + 1, "FAILED", e)

if __name__ == "__main__":
    main()

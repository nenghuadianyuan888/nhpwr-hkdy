#!/usr/bin/env python3
"""百度搜索资源平台主动推送（需站长 token）。
export BAIDU_TOKEN=xxxx ; python3 scripts/baidu_push.py
"""
import os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get("BAIDU_TOKEN", "")
HOST = "hkdy.nhpwr.com"

def urls():
    out = []
    for fn in os.listdir(ROOT):
        if fn.startswith("sitemap") and fn.endswith(".xml"):
            out += re.findall(r"<loc>(.*?)</loc>", open(os.path.join(ROOT, fn), encoding="utf-8").read())
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def main():
    if not TOKEN:
        print("缺少 BAIDU_TOKEN 环境变量，跳过百度推送"); return
    sites = [u for u in urls() if u.startswith(f"https://{HOST}/")][:10000]
    body = "\n".join(sites).encode()
    req = urllib.request.Request(
        f"http://data.zz.baidu.com/urls?site=https://{HOST}&token={TOKEN}",
        data=body, headers={"Content-Type": "text/plain"})
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.read().decode())

if __name__ == "__main__":
    main()

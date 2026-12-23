#!/usr/bin/env python3
"""百度搜索资源平台主动推送（需站长 token）。
export BAIDU_TOKEN=xxxx ; python3 scripts/baidu_push.py [--only-new]
--only-new: 只推送 new-urls.txt 中的当日新增链接；否则全量读 sitemap。
日额度由 BAIDU_DAILY_LIMIT 控制（默认 8，与站长后台配额对齐）。
"""
import os, re, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get("BAIDU_TOKEN", "")
HOST = "hkdy.nhpwr.com"
DAILY_LIMIT = int(os.environ.get("BAIDU_DAILY_LIMIT", "8"))

def _locals():
    out = []
    for dirpath, _, filenames in os.walk(ROOT):
        for fn in filenames:
            if fn.startswith("sitemap") and fn.endswith(".xml"):
                txt = open(os.path.join(dirpath, fn), encoding="utf-8").read()
                out += re.findall(r"<loc>(.*?)</loc>", txt)
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def _new():
    fp = os.path.join(ROOT, "new-urls.txt")
    if not os.path.isfile(fp):
        return []
    out = [u.strip() for u in open(fp, encoding="utf-8") if u.strip()]
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def main():
    if not TOKEN:
        print("缺少 BAIDU_TOKEN 环境变量，跳过百度推送"); return
    urls = _new() if "--only-new" in sys.argv else _locals()
    urls = [u for u in urls if u.startswith(f"https://{HOST}/")][:DAILY_LIMIT]
    if not urls:
        print("无待推送链接"); return
    body = "\n".join(urls).encode()
    req = urllib.request.Request(
        f"http://data.zz.baidu.com/urls?site=https://{HOST}&token={TOKEN}",
        data=body, headers={"Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("baidu push", len(urls), r.read().decode())
    except urllib.error.HTTPError as e:
        print("baidu push HTTP", e.code, e.read().decode())
    except Exception as e:
        print("baidu push FAILED", e)

if __name__ == "__main__":
    main()

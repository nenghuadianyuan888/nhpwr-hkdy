# -*- coding: utf-8 -*-
"""装配并渲染 hkdy.nhpwr.com 静态站点（中文根目录 + /EN 英文站）。"""
import os, re, json, shutil, html, datetime, urllib.parse
from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader
import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
TPL = os.path.join(ROOT, "gen", "templates")
HOST = config.HOST
YEAR = datetime.date.today().year

# 清理旧站点，避免残留已移除的页面；保留已提交的媒体目录 assets/uploads（CI 中 raw/ 不可用）
if os.path.exists(SITE):
    for _sub in ["products", "news", "EN", "about", "contact", "faq"]:
        _p = os.path.join(SITE, _sub)
        if os.path.exists(_p):
            shutil.rmtree(_p)
    for _f in ["index.html", "sitemap.xml", "sitemap-zh.xml", "sitemap-en.xml", "llms.txt",
               "rss.xml", "robots.txt", "CNAME", ".nojekyll"]:
        _p = os.path.join(SITE, _f)
        if os.path.exists(_p):
            os.remove(_p)
for d in ["assets/css", "assets/js", "assets/img", "assets/uploads", "assets/statics", "scripts"]:
    os.makedirs(os.path.join(SITE, d), exist_ok=True)
# 模板基础样式/脚本（Start Bootstrap Modern Business, MIT，已固化到受跟踪的 gen/static）
_static = os.path.join(ROOT, "gen", "static")
shutil.copy2(os.path.join(_static, "css", "styles.css"), os.path.join(SITE, "assets", "css", "styles.css"))
shutil.copy2(os.path.join(_static, "js", "scripts.js"), os.path.join(SITE, "assets", "js", "scripts.js"))
shutil.copy2(os.path.join(_static, "css", "custom.css"), os.path.join(SITE, "assets", "css", "custom.css"))

data = json.load(open(os.path.join(DATA, "site_data.json"), encoding="utf-8"))
products = data["products"]
news = [n for n in data["news"] if not config.news_excluded(n)]

# 每日 AI 生成的资讯（无人化追加）
_gen_news = os.path.join(DATA, "generated_news.jsonl")
if os.path.exists(_gen_news):
    for line in open(_gen_news, encoding="utf-8"):
        line = line.strip()
        if line:
            news.append(json.loads(line))
news.sort(key=lambda x: x["id"], reverse=True)

# ---------- 分类装配 ----------
def scrub_text(t):
    if not t:
        return t
    for old, new in config.SCRUB:
        t = t.replace(old, new)
    for old, new in config.OLD_CONTACT.items():
        t = t.replace(old, new)
    t = re.sub(r"0531[－\-]0531[－\-]?", config.COMPANY["tel"], t)
    return t

EXCLUDE_CATS = {"Jrwm"}
products = [p for p in products if p["cat"] not in EXCLUDE_CATS]
for p in products:
    p["title"] = scrub_text(p["title"])
    p["desc"] = scrub_text(p["desc"])
    p["kw"] = scrub_text(p["kw"])
    p["imgs"] = [i for i in p.get("imgs", []) if not config.is_blacklisted(i)]
    if not p["imgs"]:
        sp = BeautifulSoup(p.get("body_html") or "", "lxml")
        for im in sp.find_all("img"):
            s = im.get("src") or ""
            if s and not config.is_blacklisted(s):
                p["imgs"] = [s]
                break
for n in news:
    n["title"] = scrub_text(n["title"])
    n["desc"] = scrub_text(n["desc"])
    n["kw"] = scrub_text(n["kw"])
    n["imgs"] = [i for i in n.get("imgs", []) if not config.is_blacklisted(i)]

cat_map = {}
for p in products:
    cat_map.setdefault(p["cat"], []).append(p)

cats = []
for slug, prods in cat_map.items():
    cn, en = config.CATEGORY.get(slug, (slug, slug))
    cats.append({"slug": slug, "cn": cn, "en": en, "products": prods})
cats.sort(key=lambda c: c["cn"])

def cat_name(slug, lang="zh"):
    cn, en = config.CATEGORY.get(slug, (slug, slug))
    return cn if lang == "zh" else en

def section_name(sec, lang="zh"):
    return config.NEWS_SECTION.get(sec, (sec, sec))[0 if lang == "zh" else 1]

# ---------- 正文清洗 ----------
def rewrite_assets(body_html):
    if not body_html:
        return ""
    body_html = re.sub(r'src="/Wscms/Uploads/', 'src="/assets/uploads/', body_html)
    body_html = re.sub(r'src="/Uploads/', 'src="/assets/uploads/', body_html)
    body_html = re.sub(r'src="/Statics/', 'src="/assets/statics/', body_html)
    body_html = body_html.replace('src="http://www.jinfeipower.com/Wscms/Uploads/', 'src="/assets/uploads/')
    # 剔除整图旧品牌/旧电话图片，并清理留下的空标签
    soup = BeautifulSoup(body_html, "lxml")
    for im in soup.find_all("img"):
        src = im.get("src") or im.get("data-src") or ""
        if config.is_blacklisted(src):
            im.decompose()
    for tag in soup.find_all(["p", "div", "span", "li", "section"]):
        if not tag.get_text(strip=True) and not tag.find(["img", "a", "table"]):
            tag.decompose()
    body_html = str(soup)
    for old, new in config.SCRUB:
        body_html = body_html.replace(old, new)
    for old, new in config.OLD_CONTACT.items():
        body_html = body_html.replace(old, new)
    body_html = re.sub(r"0531[－\-]0531[－\-]?", config.COMPANY["tel"], body_html)
    return body_html

def lead_of(body_html, limit=120):
    soup = BeautifulSoup(body_html or "", "lxml")
    txt = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return txt[:limit] + ("…" if len(txt) > limit else "")

# 提取关于我们正文：优先读受跟踪的 data/about_body.html，CI 无 raw/ 时仍保留简介
def about_body():
    cached = os.path.join(DATA, "about_body.html")
    if os.path.exists(cached):
        return rewrite_assets(open(cached, encoding="utf-8").read())
    fp = os.path.join(RAW, "gyJf", "1.html")
    if not os.path.exists(fp):
        return ""
    soup = BeautifulSoup(open(fp, encoding="utf-8").read(), "lxml")
    for tag in soup.select(".head, .foot_nav, .foot, .qq_left, .ny_left, .mbx_nav"):
        tag.decompose()
    # 取主内容区段落
    paras = []
    for p in soup.find_all("p"):
        t = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        if len(t) > 15 and "电话" not in t and "地址" not in t and "网址" not in t:
            paras.append(t)
    body = "".join(f"<p>{html.escape(p)}</p>" for p in paras[:8])
    return rewrite_assets(body)

ABOUT_BODY = about_body()

FAQS = [
    {"q": "航空地面电源车与 400Hz 静变电源有什么区别？", "q_en": "Ground power cart vs 400Hz static frequency converter",
     "a": "电源车自带发电机组，可在无外接电源的停机坪自行发电；静变电源由市电经电力电子变换输出 400Hz/28V/270V 等航空电源，运行更安静、维护更少。",
     "a_en": "A power cart carries its own generator and can operate where no mains supply exists; a static converter transforms mains power electronically into 400Hz / 28V / 270V aviation supply, with quieter operation and less maintenance."},
    {"q": "28V 与 270V 直流电源如何选型？", "q_en": "How to select between 28V and 270V DC supplies",
     "a": "按机载设备额定电压选择：常规飞机地面供电多为 28V（28.5V）直流，部分新一代机型采用 270V 高压直流。选型时同时确认电流容量、稳压精度与保护功能。",
     "a_en": "Match the aircraft equipment rating: conventional ground supply is 28V (28.5V) DC, while newer types use 270V HVDC. Confirm current capacity, regulation accuracy and protection functions."},
    {"q": "变频电源与可编程电源有什么不同？", "q_en": "Frequency converter vs programmable supply",
     "a": "变频电源主要改变输出频率与电压，模拟不同电网工况；可编程电源可通过程序设定电压、电流、频率曲线与触发逻辑，适合科研与自动测试。",
     "a_en": "A converter mainly varies output frequency and voltage to simulate grid conditions; a programmable supply sets voltage, current, frequency profiles and trigger logic by program, ideal for R&D and automated testing."},
    {"q": "产品是否支持定制与现场安装调试？", "q_en": "Customization and on-site commissioning",
     "a": "支持按电压、功率、接口、机柜形式与使用场景定制，可提供安装调试、操作培训与售后维护。请联系我们提供参数与现场条件。",
     "a_en": "Custom designs are available for voltage, power, connectors, cabinet form and application; installation, commissioning, training and after-sales support are provided. Contact us with your specs and site conditions."},
    {"q": "如何获取报价与选型方案？", "q_en": "How to request a quote and sizing",
     "a": "通过电话、微信、WhatsApp 或邮件告知设备类型、额定参数、使用场景与数量，我们将在工作时间内给出选型建议与报价。",
     "a_en": "Send equipment type, ratings, application and quantity by phone, WeChat, WhatsApp or email; we reply with sizing advice and a quote during business hours."},
]

# ---------- 渲染环境 ----------
env = Environment(loader=FileSystemLoader(TPL), autoescape=False)
env.filters["clean"] = lambda x: re.sub(r"\s+", " ", x or "").strip()

def model_code(title):
    m = re.search(r"[A-Z]{1,4}-[A-Z0-9]{2,}", title)
    return m.group(0) if m else ""

def en_title(p):
    code = model_code(p["title"])
    cn, en = config.CATEGORY.get(p["cat"], (p["cat"], p["cat"]))
    return f"{en} {code}".strip() if code else en

# ---------- 生成页面 ----------
generated = []  # (out_path, url, lang)

def page_url(path, prefix):
    return f"https://{HOST}{prefix}{path}"

def render(tpl, out_rel, ctx, lang, prefix, cur_path):
    t = env.get_template(tpl)
    zh_path = cur_path if lang == "zh" else cur_path.replace("/EN", "", 1)
    en_path = cur_path if lang == "en" else "/EN" + cur_path
    base = dict(host=HOST, prefix=prefix, lang=lang, cur_path=cur_path,
                zh_path=zh_path, en_path=en_path,
                co=config.COMPANY, year=YEAR, cats=cats, faqs=FAQS,
                cat_name=lambda s: cat_name(s, lang), section_name=lambda s: section_name(s, lang),
                en_title=en_title)
    base.update(ctx)
    htmlout = t.render(**base)
    out = os.path.join(SITE, out_rel.lstrip("/"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(htmlout)
    generated.append((out_rel, page_url(cur_path, prefix), lang))

def build_lang(lang):
    prefix = "" if lang == "zh" else "/EN"
    L = lang
    # 首页
    featured = products[:9]
    latest = news[:6]
    render("home.html", f"{prefix}/index.html",
           {"title": ("28V直流电源_400Hz中频电源_航空电源车_大功率直流电源_济南能华机电设备有限公司" if L=="zh" else
                      "28V DC Supply, 400Hz Converter, Aviation Ground Power Cart | Jinan Nenghua"),
            "desc": ("济南能华机电设备有限公司专业生产航空电源车、400Hz/800Hz航空电源、28V/270V直流电源、变频电源、可编程电源及光伏风力逆变设备。" if L=="zh" else
                     "Jinan Nenghua manufactures aviation power carts, 400Hz/800Hz converters, 28V/270V DC supplies, frequency converters, programmable supplies and PV/wind inverters."),
            "keywords": "航空电源,直流电源,变频电源,可编程电源,400Hz,28V直流电源,270V直流电源,电源车",
            "hero_title": ("各类电源设备研发制造与系统集成" if L=="zh" else "Power Supplies R&D, Manufacturing & Integration"),
            "hero_desc": ("航空电源 · 直流电源 · 变频电源 · 可编程电源 · 光伏风力逆变，支持定制选型与安装调试。" if L=="zh" else
                          "Aviation power, DC supplies, converters, programmable supplies and PV/wind inverters, with custom sizing and commissioning."),
            "featured": featured, "latest_news": latest,
            "about_lead": ("济南能华机电设备有限公司专注各类电源设备的研发、生产与系统集成，产品覆盖航空地面供电、工业直流、变频调速、新能源变换与测试仪表等领域，可为客户提供定制选型、安装调试与售后维护。" if L=="zh" else
                           "Jinan Nenghua focuses on R&D, manufacturing and integration of power supplies, covering aviation ground power, industrial DC, variable-frequency drives, renewable conversion and test instruments, with custom sizing and after-sales support."),
            "jsonld": []}, L, prefix, "/")

    # 产品总览
    groups = [{"slug": c["slug"], "cn": c["cn"], "en": c["en"], "products": c["products"]} for c in cats]
    render("product_list.html", f"{prefix}/products/index.html",
           {"page_title": ("产品中心" if L=="zh" else "Products"),
            "page_desc": ("航空电源、直流电源、变频电源、可编程电源与新能源逆变全系列产品。" if L=="zh" else
                          "Full range of aviation, DC, converter, programmable and renewable inverter products."),
            "groups": groups}, L, prefix, "/products/")

    # 分类列表 + 产品详情
    for c in cats:
        render("product_list.html", f"{prefix}/products/{c['slug']}/index.html",
               {"page_title": c["cn"] if L=="zh" else c["en"],
                "page_desc": f"{c['cn']}系列产品" if L=="zh" else f"{c['en']} products",
                "groups": [{"slug": c["slug"], "cn": c["cn"], "en": c["en"], "products": c["products"]}]},
               L, prefix, f"/products/{c['slug']}/")
    for p in products:
        body = rewrite_assets(p["body_html"])
        render("product_detail.html", f"{prefix}/products/{p['cat']}/{p['id']}/index.html",
               {"title": p["title"] if L=="zh" else en_title(p),
                "desc": p["desc"] or lead_of(body), "keywords": p["kw"],
                "p": p, "body_html": body, "jsonld": []}, L, prefix,
               f"/products/{p['cat']}/{p['id']}/")

    # 资讯
    render("news_list.html", f"{prefix}/news/index.html",
           {"page_title": ("新闻资讯" if L=="zh" else "News"),
            "page_desc": ("行业动态、产品知识与企业资讯。" if L=="zh" else "Industry updates, product knowledge and company news."),
            "news": news}, L, prefix, "/news/")
    for n in news:
        body = rewrite_assets(n["body_html"])
        n["lead"] = lead_of(body)
        render("news_post.html", f"{prefix}/news/{n['section']}/{n['id']}/index.html",
               {"title": n["title"] if L=="zh" else (n["title"]),
                "desc": n["desc"] or n["lead"], "keywords": n["kw"],
                "n": n, "body_html": body, "jsonld": []}, L, prefix,
               f"/news/{n['section']}/{n['id']}/")

    # 静态页
    render("about.html", f"{prefix}/about/index.html",
           {"title": ("公司介绍 - 济南能华机电设备有限公司" if L=="zh" else "Company - Jinan Nenghua"),
            "desc": "济南能华机电设备有限公司简介。" if L=="zh" else "About Jinan Nenghua Electromechanical Equipment Co., Ltd.",
            "body_html": ABOUT_BODY}, L, prefix, "/about/")
    render("contact.html", f"{prefix}/contact/index.html",
           {"title": ("联系我们 - 济南能华机电设备有限公司" if L=="zh" else "Contact - Jinan Nenghua"),
            "desc": "联系方式、电话、微信、WhatsApp、邮箱与地址。" if L=="zh" else "Contact: phone, WeChat, WhatsApp, email and address."},
           L, prefix, "/contact/")
    render("faq.html", f"{prefix}/faq/index.html",
           {"title": ("常见问题" if L=="zh" else "FAQ"), "desc": "电源选型与产品常见问题。"}, L, prefix, "/faq/")

build_lang("zh")
build_lang("en")
print(f"rendered pages: {len(generated)}")

# ---------- 复制素材 ----------
import urllib.request, urllib.parse

def resync_assets():
    """补抓 raw HTML 中引用但本地缺失的素材。"""
    refs = set()
    for dp, _, fns in os.walk(RAW):
        for fn in fns:
            if not fn.endswith(".html"):
                continue
            txt = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
            for m in re.findall(r'(?:src|href)="([^"]+)"', txt):
                if m.startswith(("/Wscms/Uploads/", "/Uploads/", "/uploads/")):
                    refs.add(m)
    missing = 0
    for ref in refs:
        rel = ref.split("/Uploads/")[-1] if "/Uploads/" in ref else ref.lstrip("/")
        fp = os.path.join(RAW, "Wscms", "Uploads", rel)
        if os.path.exists(fp) and os.path.getsize(fp) > 0:
            continue
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        url = config.SOURCE + "/Wscms/Uploads/" + rel
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": config.SOURCE + "/"})
            with urllib.request.urlopen(req, timeout=20) as r:
                open(fp, "wb").write(r.read())
            missing += 1
        except Exception:
            pass
    print(f"assets resynced: {missing}")

resync_assets()

# ---------- 素材白名单打包（只保留正文/卡片实际引用的图，剔除未引用与黑名单旧品牌图） ----------
def _collect_refs():
    uploads, statics = set(), set()

    def scan(html):
        if not html:
            return
        sp = BeautifulSoup(html, "lxml")
        for im in sp.find_all("img"):
            s = im.get("src") or im.get("data-src") or ""
            if config.is_blacklisted(s):
                continue
            if "/assets/uploads/" in s:
                uploads.add(s.split("/assets/uploads/", 1)[1])
            elif "/assets/statics/" in s:
                statics.add(s.split("/assets/statics/", 1)[1])

    for p in products:
        scan(" ".join(p.get("imgs", [])))
        scan(rewrite_assets(p["body_html"]))
    for n in news:
        scan(" ".join(n.get("imgs", [])))
        scan(rewrite_assets(n["body_html"]))
    scan(ABOUT_BODY)
    return uploads, statics

UPLOAD_REFS, STATIC_REFS = _collect_refs()
CLEANED = os.path.join(ROOT, "gen", "static", "uploads")

def _copy_whitelist(refs, dst_rel, raw_roots):
    dst = os.path.join(SITE, dst_rel)
    os.makedirs(dst, exist_ok=True)
    for rel in refs:
        cleaned = os.path.join(CLEANED, rel)
        cands = [cleaned] + [os.path.join(RAW, r, rel) for r in raw_roots]
        src = next((c for c in cands if os.path.exists(c) and os.path.getsize(c) > 0), None)
        if not src:
            continue
        op = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(op), exist_ok=True)
        shutil.copy2(src, op)

def _prune(dst_rel, keep):
    dst = os.path.join(SITE, dst_rel)
    if not os.path.isdir(dst):
        return
    for dp, _, fns in os.walk(dst):
        for fn in fns:
            sp = os.path.join(dp, fn)
            rel = os.path.relpath(sp, dst)
            if rel not in keep:
                os.remove(sp)

_copy_whitelist(UPLOAD_REFS, "assets/uploads", ["Wscms/Uploads", "Uploads"])
_copy_whitelist(STATIC_REFS, "assets/statics", ["Statics"])
_prune("assets/uploads", UPLOAD_REFS)
_prune("assets/statics", STATIC_REFS)
print(f"whitelist assets: {len(UPLOAD_REFS)} uploads, {len(STATIC_REFS)} statics")
# 二维码
os.makedirs(os.path.join(SITE, "assets", "img"), exist_ok=True)
shutil.copy2(os.path.join(ROOT, "gen", "static", "img", "wechat-qr.jpg"),
             os.path.join(SITE, "assets", "img", "wechat-qr.jpg"))
shutil.copy2(os.path.join(ROOT, "gen", "static", "img", "whatsapp-qr.jpg"),
             os.path.join(SITE, "assets", "img", "whatsapp-qr.jpg"))

# 推送脚本 + IndexNow key
shutil.copytree(os.path.join(ROOT, "gen", "static", "scripts"), os.path.join(SITE, "scripts"), dirs_exist_ok=True)
open(os.path.join(SITE, "ba6036a3f7f843879bb61e0f9a3cee48.txt"), "w", encoding="utf-8").write(
    "ba6036a3f7f843879bb61e0f9a3cee48\n")

# ---------- SEO / GEO 文件 ----------
os.makedirs(os.path.join(SITE, "scripts"), exist_ok=True)
urls = [u for _, u, _ in generated]
zh_urls = [u for _, u, l in generated if l == "zh"]
en_urls = [u for _, u, l in generated if l == "en"]

# robots.txt
open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(
    f"User-agent: *\nAllow: /\nSitemap: https://{HOST}/sitemap.xml\n")

# sitemap 索引
def sitemap_xml(us):
    today = datetime.date.today().isoformat()
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in us:
        out.append(f"<url><loc>{u}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq></url>")
    out.append("</urlset>")
    return "\n".join(out)

open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(sitemap_xml(urls))
open(os.path.join(SITE, "sitemap-zh.xml"), "w", encoding="utf-8").write(sitemap_xml(zh_urls))
open(os.path.join(SITE, "sitemap-en.xml"), "w", encoding="utf-8").write(sitemap_xml(en_urls))

# llms.txt（AI/GEO 数据索引）
llms = [f"# {HOST}", "",
        f"> {config.COMPANY['name']}（{config.COMPANY['en']}）", "",
        f"- Home: https://{HOST}/",
        f"- Products: https://{HOST}/products/",
        f"- News: https://{HOST}/news/",
        f"- About: https://{HOST}/about/",
        f"- Contact: https://{HOST}/contact/",
        f"- English site: https://{HOST}/EN/", "",
        "## Product categories", ""]
for c in cats:
    llms.append(f"- {c['cn']}: https://{HOST}/products/{c['slug']}/")
llms += ["", "## Contact", "",
         f"- Tel: {config.COMPANY['tel']}", f"- Mobile / WeChat: {config.COMPANY['mobile']}",
         f"- WhatsApp: {config.COMPANY['whatsapp']}", f"- Email: {config.COMPANY['email']}",
         f"- Address: {config.COMPANY['addr']}", ""]
open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8").write("\n".join(llms))

# RSS
rss = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<rss version="2.0"><channel>',
       f"<title>{HOST} News</title><link>https://{HOST}/</link><description>Power supply products and news</description>"]
for n in news[:30]:
    rss.append(f"<item><title>{html.escape(n['title'])}</title><link>https://{HOST}/news/{n['section']}/{n['id']}/</link><pubDate>{n['date']}</pubDate></item>")
rss.append("</channel></rss>")
open(os.path.join(SITE, "rss.xml"), "w", encoding="utf-8").write("\n".join(rss))

# CNAME / nojekyll
open(os.path.join(SITE, "CNAME"), "w").write(HOST + "\n")
open(os.path.join(SITE, ".nojekyll"), "w").write("")

# GitHub Pages 部署工作流（仓库根 .github/workflows，GitHub 才识别）
wf_dir = os.path.join(ROOT, ".github", "workflows")
os.makedirs(wf_dir, exist_ok=True)
open(os.path.join(wf_dir, "deploy.yml"), "w", encoding="utf-8").write(
"""name: Deploy static site to Pages
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Stage site files
        run: |
          mkdir -p _site
          rsync -a --exclude='.git' --exclude='_site' --exclude='gen' --exclude='data' --exclude='raw' --exclude='staging' site/ _site/
      - uses: actions/configure-pages@v5
        with:
          enablement: true
      - uses: actions/upload-pages-artifact@v3
        with:
          path: _site
      - id: deployment
        uses: actions/deploy-pages@v4
""")

# 每日自动发布工作流
open(os.path.join(wf_dir, "daily-publish.yml"), "w", encoding="utf-8").write(
"""name: Daily publish (10 articles/day)
on:
  schedule:
    - cron: "10 1 * * *"
  workflow_dispatch:
    inputs:
      count:
        description: "文章数量"
        default: "10"
        required: false
permissions:
  contents: write
  pages: write
  id-token: write
concurrency:
  group: daily-publish
  cancel-in-progress: false
jobs:
  publish:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install --quiet jinja2 beautifulsoup4 lxml
      - name: Generate daily articles and rebuild
        env:
          NH_DAILY_N: ${{ github.event.inputs.count || '10' }}
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BAIDU_TOKEN: ${{ secrets.BAIDU_TOKEN }}
          LLM_BASE_URL: ${{ secrets.LLM_BASE_URL }}
          LLM_MODEL: ${{ secrets.LLM_MODEL }}
          LLM_API_KEY: ${{ secrets.LLM_API_KEY }}
          LLM_MAX_TOKENS: ${{ secrets.LLM_MAX_TOKENS || '1600' }}
        run: python3 gen/generator_daily.py
      - name: Stage site files
        run: |
          mkdir -p _site
          rsync -a --exclude='.git' --exclude='_site' --exclude='gen' --exclude='data' --exclude='raw' --exclude='staging' site/ _site/
      - uses: actions/configure-pages@v5
        with:
          enablement: true
      - uses: actions/upload-pages-artifact@v3
        with:
          path: _site
      - id: deployment
        uses: actions/deploy-pages@v4
""")

# README
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(
f"""# {HOST} — {config.COMPANY['name']}

静态站点（GitHub Pages），由 jinfeipower.com 整站迁移，含中文根目录与 `/EN` 英文站。

## 目录结构
- `/products/` 产品中心（分类 + 详情）
- `/news/` 新闻资讯 / 产品知识 / 企业风采
- `/about/` 公司介绍 · `/contact/` 联系我们 · `/faq/` 常见问题
- `/EN/` 英文镜像
- `sitemap.xml` `sitemap-zh.xml` `sitemap-en.xml` `llms.txt` `rss.xml`
- `scripts/indexnow.py` IndexNow 推送；`scripts/baidu_push.py` 百度主动推送

## 无人化更新
`.github/workflows/daily-publish.yml` 每天 09:10（北京时间）运行 `gen/generator_daily.py`，
生成 10 篇资讯并重建站点、提交推送，随后向 IndexNow / 百度主动推送新增链接；内容追加到 `data/generated_news.jsonl`。

### AI 写作后端（OpenAI 兼容）
生成器优先调用配置的 LLM 接口；未配置或调用失败时自动回退本地长文模板，定时任务不中断。
在仓库 **Settings → Secrets and variables → Actions** 配置：
- `LLM_BASE_URL`：兼容端点，如 `https://ark.cn-beijing.volces.com/api/v3`
- `LLM_MODEL`：模型名（如 `doubao-pro-32k`、`deepseek-chat`、`gpt-4o-mini`）
- `LLM_API_KEY`：接口密钥
- `LLM_MAX_TOKENS`：可选，默认 1600

AI 输出会被清洗：剥离脚本/外链，替换旧品牌与旧联系方式，禁止在正文出现电话、微信、邮箱、地址；联系方式统一由页面模板追加。

## 联系
电话 {config.COMPANY['tel']} · 微信/手机 {config.COMPANY['mobile']} · WhatsApp {config.COMPANY['whatsapp']} · {config.COMPANY['email']}
""")

print("SEO/GEO files written.")

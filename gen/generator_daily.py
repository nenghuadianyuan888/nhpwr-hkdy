# -*- coding: utf-8 -*-
"""每日 AI 资讯生成器：依据站内产品/分类生成 10 篇文章，重建站点并提交推送。
可在 GitHub Actions 定时运行，也可在云主机 cron 调用；内容追加到 data/generated_news.jsonl。
"""
import os, re, json, subprocess, datetime, random, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "gen")
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
JSONL = os.path.join(DATA, "generated_news.jsonl")
REPO = "nenghuadianyuan888/nhpwr-hkdy"
HOST = "hkdy.nhpwr.com"

random.seed(datetime.date.today().toordinal())

def load():
    if not os.path.exists(JSONL):
        return []
    return [json.loads(l) for l in open(JSONL, encoding="utf-8") if l.strip()]

def save(recs):
    with open(JSONL, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

data = json.load(open(os.path.join(DATA, "site_data.json"), encoding="utf-8"))
products = data["products"]
try:
    from config import CATEGORY
except ImportError:
    CATEGORY = {}
# slug -> 中文名；排除招聘类
cats = {}
for p in products:
    slug = p["cat"]
    if slug == "Jrwm":
        continue
    cn = CATEGORY.get(slug, (slug, slug))[0]
    cats.setdefault(slug, (cn, p["title"]))

ASPECTS = [
    ("选型要点", "在选型时需要结合额定电压、电流容量、频率范围、稳压稳流精度、保护功能与使用场景综合评估"),
    ("应用场景", "广泛应用于航空地面保障、工业直流供电、变频测试、新能源变换与装备检修等场合"),
    ("技术解读", "通过高频电力电子变换与闭环控制实现稳定输出，具备过压、过流、过热与短路保护"),
    ("维护保养", "日常使用中应保持通风散热、定期检查接线与绝缘，长期停机后先空载通电检查再带载运行"),
    ("行业动态", "随着装备升级与新能源接入，电源设备向模块化、可编程、双向变换与高可靠性方向发展"),
]
SECTIONS = ["xwzx", "cpzs", "xwzx", "qyfc", "cpzs"]
DAILY_N = int(os.environ.get("NH_DAILY_N", "10"))

def clean_name(t):
    """把源站关键词串/品牌尾缀的产品标题收敛为干净的产品名。"""
    t = (t or "").strip()
    t = t.split("_")[0].strip()
    t = re.sub(r"[-–—]\s*(能华机电航空电源|航空电源|锦飞.*)$", "", t).strip()
    return t or "电源设备"

def body_html(cat_cn, aspect_desc, prod_title):
    prod = clean_name(prod_title)
    return (
        f"<p>济南能华机电设备有限公司专注各类电源设备的研发、制造与系统集成。"
        f"本文围绕{cat_cn}相关技术与应用进行说明，供选型与使用参考。</p>"
        f"<p>{aspect_desc}。针对不同工况，设备可在电压、电流、频率、接口形式上进行配套设计，"
        f"并可按现场条件提供安装调试与售后维护支持。</p>"
        f"<p>典型产品包括：{prod}。设备输出稳定、保护齐全，适用于对供电连续性与可靠性要求较高的场合。</p>"
        f"<p>如需{cat_cn}的具体型号、参数表或选型方案，请通过电话 0531-68684888、微信/手机 18766446695、"
        f"WhatsApp +8618766446695 或邮件 18766446695@163.com 联系我们，工作时间内给出配置建议与报价。</p>"
    )

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True)

def main():
    recs = load()
    today = datetime.date.today().isoformat()
    today_count = sum(1 for r in recs if r["date"] == today)
    if today_count >= DAILY_N and not os.environ.get("NH_FORCE"):
        print(f"今日已生成 {today_count} 篇，跳过。")
        return

    pool = list(cats.items())
    if not pool:
        print("无产品分类可用于生成"); return
    used = {r["title"] for r in recs}
    start_id = max([int(re.sub(r"\D", "", r["id"]) or 0) for r in recs] + [1000]) + 1
    new_recs = []
    i = 0
    while len(new_recs) < DAILY_N:
        slug, (cat_cn, prod_title) = pool[i % len(pool)]
        aspect, desc = ASPECTS[i % len(ASPECTS)]
        title = f"{cat_cn}：{aspect}与应用说明"
        if title in used:
            title = f"{cat_cn}：{aspect}参考（{today[5:]}）"
        if title in used:
            i += 1; continue
        sec = SECTIONS[i % len(SECTIONS)]
        rec = {
            "id": str(start_id + len(new_recs)),
            "section": sec,
            "date": today,
            "title": title,
            "body_html": body_html(cat_cn, desc, prod_title),
            "kw": f"{cat_cn},电源,选型",
            "desc": f"{cat_cn}的{aspect}、应用场景与选型参考，济南能华机电设备有限公司。",
            "auto": True,
        }
        new_recs.append(rec)
        used.add(title)
        i += 1

    recs.extend(new_recs)
    save(recs)
    print(f"追加生成 {len(new_recs)} 篇资讯。")

    # 重建站点
    subprocess.run([sys.executable, os.path.join(GEN, "build.py")], check=True)

    # 提交并推送
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        git("remote", "set-url", "origin", f"https://x-access-token:{token}@github.com/{REPO}.git")
    git("config", "user.name", "nenghuadianyuan888")
    git("config", "user.email", "18766446695@163.com")
    git("add", ".")
    git("commit", "-m", f"daily: add {len(new_recs)} auto articles {today}")
    git("push", "origin", "main")

    # 主动推送新增 URL（IndexNow；百度需 token，缺失跳过）
    os.makedirs(SITE, exist_ok=True)
    new_urls = [f"https://{HOST}/news/{r['section']}/{r['id']}/" for r in new_recs]
    with open(os.path.join(SITE, "new-urls.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(new_urls) + "\n")
    subprocess.run([sys.executable, os.path.join(SITE, "scripts", "indexnow.py"), "--only-new"], cwd=SITE)
    if os.environ.get("BAIDU_TOKEN"):
        subprocess.run([sys.executable, os.path.join(SITE, "scripts", "baidu_push.py"), "--only-new"], cwd=SITE)
    print("完成。")

if __name__ == "__main__":
    main()

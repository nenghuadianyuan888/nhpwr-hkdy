# -*- coding: utf-8 -*-
"""每日 AI 资讯生成器：依据站内产品/分类生成 10 篇文章，重建站点并提交推送。

AI 后端（OpenAI 兼容 /chat/completions）通过环境变量配置：
  LLM_BASE_URL   如 https://ark.cn-beijing.volces.com/api/v3
  LLM_API_KEY    密钥（写入仓库 Secret，勿提交到代码）
  LLM_MODEL      模型名，如 doubao-pro-32k / deepseek-chat / gpt-4o-mini
  LLM_MAX_TOKENS 输出上限，默认 1600
未配置 LLM_API_KEY 或调用失败时，自动回退到本地长文模板，保证定时任务不中断。
内容追加到 data/generated_news.jsonl。
"""
import os, re, json, subprocess, datetime, random, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "gen")
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
JSONL = os.path.join(DATA, "generated_news.jsonl")
REPO = "nenghuadianyuan888/nhpwr-hkdy"
HOST = "hkdy.nhpwr.com"

try:
    from config import CATEGORY, SCRUB, OLD_CONTACT, COMPANY
except ImportError:
    sys.path.insert(0, GEN)
    from config import CATEGORY, SCRUB, OLD_CONTACT, COMPANY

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


# ---------- AI 后端 ----------

def llm_configured():
    return bool(os.environ.get("LLM_API_KEY") and os.environ.get("LLM_BASE_URL"))


def _scrub_html(html):
    """清洗 AI 输出：去掉脚本/外链，替换旧品牌与旧联系方式。"""
    if not html:
        return ""
    html = re.sub(r"```html\s*", "", html)
    html = re.sub(r"```", "", html)
    html = re.sub(r"<script[\s\S]*?</script>", "", html, flags=re.I)
    html = re.sub(r"<iframe[\s\S]*?</iframe>", "", html, flags=re.I)
    html = re.sub(r"<object[\s\S]*?</object>", "", html, flags=re.I)
    for old, new in SCRUB + list(OLD_CONTACT.items()):
        html = html.replace(old, new)
    # 兜底：抹掉任何 11 位旧手机号、旧域名样式，避免 AI 编造联系方式
    html = re.sub(r"1[3-9]\d{9}", COMPANY["mobile"], html)
    html = re.sub(r"[\w.-]+@[\w.-]+\.\w+", COMPANY["email"], html)
    return html.strip()


def call_llm(system, user):
    """调用 OpenAI 兼容 /chat/completions，返回文本；失败返回 None。"""
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    key = os.environ["LLM_API_KEY"]
    model = os.environ.get("LLM_MODEL", "doubao-pro-32k")
    max_tokens = int(os.environ.get("LLM_MAX_TOKENS", "1600"))
    url = base + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.7,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.loads(r.read().decode("utf-8"))
    return body["choices"][0]["message"]["content"]


def ai_body(cat_cn, prod, aspect):
    if not llm_configured():
        return None
    system = (
        "你是工业电源设备企业官网的资深内容编辑，为济南能华机电设备有限公司撰写产品知识与技术资讯文章。"
        "只输出 HTML 片段（允许 <h2>、<p>、<ul>、<ol>、<li>、<strong>），不要 Markdown 代码块，不要脚本与外链。"
        "不要虚构具体型号、参数、价格、认证编号；不要在正文里写电话、微信、邮箱、地址等联系方式；"
        "品牌只能出现「济南能华机电设备有限公司」。"
    )
    user = (
        f"围绕分类「{cat_cn}」、参考产品「{prod}」、写作角度「{aspect}」撰写一篇文章。"
        "需包含六个小节：概述、技术特点、选型要点、应用场景、维护保养、结语，每节配一个 <h2> 标题。"
        "正文 800–1000 字，段落连贯，自然融入关键词「" + cat_cn + "」，避免关键词堆砌与空话套话。"
    )
    try:
        out = _scrub_html(call_llm(system, user))
        if out.count("<p>") + out.count("<li>") >= 3:
            return out
    except Exception as e:
        print(f"[LLM] 调用失败，回退模板：{e}")
    return None


# ---------- 本地长文兜底模板 ----------

def fallback_body(cat_cn, prod, aspect, aspect_desc):
    c = COMPANY
    return (
        f"<h2>一、概述</h2>"
        f"<p>{c['name']}长期专注各类电源设备的研发、制造与系统集成。本文围绕{cat_cn}的技术特点、"
        f"选型思路与使用维护进行说明，供设备采购、工程配套与现场使用参考。{cat_cn}面向对供电稳定性、"
        f"可靠性与连续运行能力要求较高的工况，可在电压、电流、频率与接口形式上按现场需求配套设计。</p>"
        f"<h2>二、技术特点</h2>"
        f"<ul>"
        f"<li>采用闭环控制实现稳定输出，电压、电流波动控制在较小范围内，适合负载变化较多的场合。</li>"
        f"<li>具备过压、过流、过热、短路等保护环节，故障时可及时切断或限幅，保护负载与设备自身。</li>"
        f"<li>结构以模块化、标准化为基础，便于维护更换；柜体散热与接线布置兼顾现场安装与检修空间。</li>"
        f"<li>可根据工况定制输入输出规格、控制方式与通信接口，适配不同配电与测试系统。</li>"
        f"</ul>"
        f"<h2>三、选型要点</h2>"
        f"<p>{aspect_desc}。选型时建议先明确负载的额定电压、额定电流、功率裕量、频率范围、"
        f"稳压稳流精度、保护需求以及工作环境温度与安装条件，再确定机型与配置。{aspect}环节应结合"
        f"现场实际负载特性与长期运行规划综合评估，预留合理的功率与功能裕量。</p>"
        f"<ul>"
        f"<li>确认输出电压、电流与功率是否覆盖负载峰值，并留有一定余量。</li>"
        f"<li>核对输入电源制式、频率、相数与现场配电是否一致。</li>"
        f"<li>明确需要的保护功能、显示方式、控制方式与可选通信接口。</li>"
        f"<li>评估安装空间、散热条件、噪声要求以及后续扩容可能。</li>"
        f"</ul>"
        f"<h2>四、应用场景</h2>"
        f"<p>{cat_cn}可服务于工业直流供电、装备检修、测试试验、新能源变换及配套保障等多种场合。"
        f"典型产品包括：{prod}。设备可与配电屏、负载、控制系统及检测仪表协同组成完整供电方案，"
        f"满足不同行业对电源连续性与稳定性的要求。</p>"
        f"<h2>五、维护保养</h2>"
        f"<p>日常使用中应保持设备通风散热良好，定期检查接线端子、绝缘状态与散热风道；"
        f"长期停机后建议先空载通电检查，确认无异常再逐步带载运行。出现异响、异味、温升异常或"
        f"保护动作频繁时，应停机排查，避免带病运行影响负载与设备寿命。</p>"
        f"<h2>六、结语</h2>"
        f"<p>{cat_cn}的合理选型与规范使用，直接影响供电质量与设备长期可靠性。如需具体型号、"
        f"参数表或配套方案，可通过页面联系方式与{c['name']}销售与技术团队沟通，"
        f"由工程师结合现场工况给出配置建议与报价。</p>"
    )


def contact_p(cat_cn):
    c = COMPANY
    return (
        f"<p>如需{cat_cn}的具体型号、参数表或选型方案，请通过电话 {c['tel']}、"
        f"微信/手机 {c['mobile']}、WhatsApp {c['whatsapp']} 或邮件 {c['email']} 联系我们，"
        f"工作时间内给出配置建议与报价。</p>"
    )


def build_body(cat_cn, prod, aspect, aspect_desc):
    body = ai_body(cat_cn, prod, aspect) or fallback_body(cat_cn, prod, aspect, aspect_desc)
    body = _scrub_html(body)
    # 联系方式统一由模板追加，避免 AI 编造
    body += contact_p(cat_cn)
    return body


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
        prod = clean_name(prod_title)
        body = build_body(cat_cn, prod, aspect, desc)
        rec = {
            "id": str(start_id + len(new_recs)),
            "section": sec,
            "date": today,
            "title": title,
            "body_html": body,
            "kw": f"{cat_cn},电源,选型",
            "desc": f"{cat_cn}的{aspect}、应用场景与选型参考，{COMPANY['name']}。",
            "auto": True,
        }
        new_recs.append(rec)
        used.add(title)
        i += 1

    recs.extend(new_recs)
    save(recs)
    print(f"追加生成 {len(new_recs)} 篇资讯（AI={'on' if llm_configured() else 'fallback-template'}）。")

    subprocess.run([sys.executable, os.path.join(GEN, "build.py")], check=True)

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        git("remote", "set-url", "origin", f"https://x-access-token:{token}@github.com/{REPO}.git")
    git("config", "user.name", "nenghuadianyuan888")
    git("config", "user.email", "18766446695@163.com")
    git("add", ".")
    git("commit", "-m", f"daily: add {len(new_recs)} auto articles {today}")
    git("push", "origin", "main")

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

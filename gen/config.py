# -*- coding: utf-8 -*-
"""hkdy.nhpwr.com 站点配置（由 jinfeipower.com 整站迁移，济南能华机电设备有限公司）。"""
import os

HOST = "hkdy.nhpwr.com"
REPO = "nhpwr-hkdy"
SOURCE = "https://www.jinfeipower.com"

COMPANY = {
    "name": "济南能华机电设备有限公司",
    "short": "能华机电",
    "en": "Jinan Nenghua Electromechanical Equipment Co., Ltd.",
    "addr": "济南市高新区联合财富广场1号楼1506",
    "tel": "0531-68684888",
    "mobile": "18766446695",
    "wechat": "18766446695",
    "whatsapp": "+8618766446695",
    "email": "18766446695@163.com",
    "addr_en": "Room 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China",
    "hours": "周一至周六 08:30–18:00",
    "hours_en": "Mon–Sat 08:30–18:00 (CST)",
}

# 一级系列（导航）
SERIES = [
    {"slug": "aviation", "cn": "航空电源系列", "en": "Aviation Power Supplies",
     "children": ["285Vzldy", "400HZzpdy", "28Vnbdy", "270vhkzldy", "36vJyhkzpJbdy",
                  "zJnbdy", "kpJbdy", "hkfJ55", "hkfJ56"]},
    {"slug": "dc", "cn": "直流电源系列", "en": "DC Power Supplies", "children": ["gkad"]},
    {"slug": "frequency", "cn": "变频电源系列", "en": "Frequency Converters", "children": ["ycfdJblq"]},
    {"slug": "program", "cn": "可编程电源系列", "en": "Programmable Power Supplies", "children": ["JzlJcdy"]},
    {"slug": "renewable", "cn": "光伏/风力/逆变系列", "en": "PV / Wind / Inverter",
     "children": ["dl220Vnbdy", "fJkzq", "fJlwnbq", "fJblq", "znwwglrJ", "sxcnnbq"]},
    {"slug": "instrument", "cn": "测试仪器仪表系列", "en": "Test Instruments", "children": ["csyqybxl"]},
]

# 二级/单级分类 slug -> (中文名, 英文名)
CATEGORY = {
    "285Vzldy": ("航空电源车", "Aircraft Ground Power Carts"),
    "400HZzpdy": ("400HZ / 800HZ航空电源", "400Hz / 800Hz Aviation Power"),
    "28Vnbdy": ("28V直流电源", "28V DC Power Supply"),
    "270vhkzldy": ("270V直流电源", "270V DC Power Supply"),
    "36vJyhkzpJbdy": ("航空大功率高压直流电源", "High-Power HVDC Aviation Supply"),
    "zJnbdy": ("28V便携式启动电源", "28V Portable Start Power Supply"),
    "kpJbdy": ("航空逆变电源", "Aviation Inverter Power Supply"),
    "hkfJ55": ("模块电源", "Modular Power Supply"),
    "hkfJ56": ("航空附件", "Aviation Accessories"),
    "gkad": ("直流电源系列", "DC Power Supply Series"),
    "ycfdJblq": ("变频电源系列", "Frequency Conversion Power Supply"),
    "JzlJcdy": ("可编程电源系列", "Programmable Power Supply Series"),
    "dl220Vnbdy": ("电力220V逆变电源", "220V Power Inverter"),
    "fJkzq": ("风机控制器", "Wind Turbine Controller"),
    "fJlwnbq": ("风机离网逆变器", "Off-Grid Wind Inverter"),
    "fJblq": ("风机变流器", "Wind Power Converter"),
    "znwwglrJ": ("智能微网管理软件", "Smart Microgrid Management Software"),
    "sxcnnbq": ("双向储能逆变器", "Bidirectional Energy Storage Inverter"),
    "csyqybxl": ("测试仪器仪表系列", "Test Instruments Series"),
    # 源站其余分类，按页面标题补名
    "hkdmdyc": ("航空地面电源车", "Aviation Ground Power Vehicle"),
    "bpdy": ("变频电源", "Variable-Frequency Power Supply"),
    "wpwydy": ("稳压电源", "Voltage-Stabilized Power Supply"),
    "addy": ("岸电电源", "Shore Power Supply"),
    "ckzlwywldy": ("车载直流稳压电源", "Vehicle DC Regulated Power Supply"),
    "mnzlwywldy": ("民用直流稳压电源", "Civil DC Regulated Power Supply"),
    "zxhpzydy": ("整流变频电源", "Rectified Variable-Frequency Supply"),
    "dglzldy": ("大功率直流电源", "High-Power DC Power Supply"),
    "zlhly": ("整流电源", "Rectifier Power Supply"),
    "dddJdy": ("直流电源", "DC Power Supply"),
    "smcdd": ("智能充电设备", "Smart Charging Equipment"),
    "sxzldy": ("双向直流电源", "Bidirectional DC Power Supply"),
    "gfnbq": ("光伏逆变器", "PV Inverter"),
    "Jcdy": ("直流电源", "DC Power Supply"),
    "JldJcdy": ("交流稳压电源", "AC Regulated Power Supply"),
    "dldccfdJcsb": ("动力电池充放电检测设备", "Battery Charge/Discharge Test Equipment"),
    "cnJznww": ("航空电源系列", "Aviation Power Supply Series"),
}

NEWS_SECTION = {
    "xwzx": ("新闻资讯", "News"),
    "cpzs": ("产品知识", "Product Knowledge"),
    "qyfc": ("企业风采", "Company News"),
}

# 源站需要剔除的旧品牌/联系方式/统计脚本
SCRUB = [
    ("济南锦飞机电设备有限公司", COMPANY["name"]),
    ("锦飞电源", COMPANY["short"]),
    ("锦飞机电", COMPANY["name"]),
    ("锦飞", COMPANY["short"]),
]

# 整图旧品牌/旧电话促销长图与旧品牌车辆图：站点不引用、不打包
# 以 basename 包含下列数字段匹配，避免改路径后失配
IMAGE_BLACKLIST = {
    # 2024-10-26 蓝色促销长图（旧电话 135-8317-0082）
    "1729910894643663", "1729911655894814", "1729911704599775", "1729921472522602",
    "1729926241981492", "1729926280948114", "1729926298325334", "1729926473485736",
    # 2024-10-27 蓝色促销长图（旧电话 135-8317-0082）
    "1729995360994717", "1729997429260444", "1729998836275568", "1729998970889956",
    "1729999088377430", "1729999188346214", "1730011700630025", "1730011803803620",
    "1730012758575025", "1730014619729025",
    # 旧品牌厢式车（车身白字“锦飞电源”+旧手机号）
    "1524277607782", "1524277612903771",
    # 2020 横版旧品牌 banner（锦飞电源设备 + 138-6418-8801）
    "15863994361004153812",
}

def is_blacklisted(src):
    if not src:
        return False
    base = os.path.basename(src)
    return any(tok in base for tok in IMAGE_BLACKLIST)

# 旧电话/手机/邮箱/地址/QQ（仅在保留正文时替换为新信息）
OLD_CONTACT = {
    "0531-88275356": COMPANY["tel"],
    "0531-59836557": COMPANY["tel"],
    "59836557": COMPANY["tel"],
    "88275356": COMPANY["tel"],
    "0531-59508006": COMPANY["tel"],
    "0531－59508006": COMPANY["tel"],
    "59508006": COMPANY["tel"],
    "13864188801": COMPANY["mobile"],
    "13583170082": COMPANY["mobile"],
    "135-8317-0082": COMPANY["mobile"],
    "13854188980": COMPANY["mobile"],
    "jnjf168@126.com": COMPANY["email"],
    "山东省济南市天桥区梓东大道299号": COMPANY["addr"],
    "山东省济南市天桥区308国道北梓东大道1号": COMPANY["addr"],
    "www.hk28v.com": HOST,
    "hk28v.com": HOST,
    "www.jinfeipower.com": HOST,
    "翟经理": "销售经理",
}

# 过时的招聘类资讯（旧 HR 帖，不再发布）
EXCLUDE_NEWS_TITLE = ("招聘",)

def news_excluded(n):
    return any(t in (n.get("title") or "") for t in EXCLUDE_NEWS_TITLE)

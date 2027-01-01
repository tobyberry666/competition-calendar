"""人工核对的赛事入口。参考资料只用于查阅，不从校赛通知推断国赛日程。"""

from typing import NamedTuple


class Entry(NamedTuple):
    official: str = ""
    reference: str = ""
    alternate: str = ""
    # 部分主页只支持 HTTP 或会拦截正常浏览器。保留原站，优先提供可访问的资料。
    prefer_reference: bool = False


# 精确比赛名称匹配，禁止按“化学”“设计”等关键字跨赛事套用。
INNOVATION = Entry(
    official="https://cy.ncss.cn",
    reference="https://jw.cdu.edu.cn/info/1043/12294.htm",
    alternate="https://www.moe.gov.cn/srcsite/A08/s5672/202607/t20260731_1445670.html",
)
LINKS = {
    "中国国际大学生创新大赛": INNOVATION,
    "中国国际“互联网+”大学生创新创业大赛": INNOVATION,
    "中国大学生机械工程创新创意大赛": Entry(
        reference="https://www.cmes.org/notice/010c5f85554e440e99d702008b58a26f.html",
        alternate="https://www.hsu.edu.cn/35/bf/c3148a210367/page.htm",
    ),
    "全国大学生信息安全竞赛": Entry(
        reference="https://cybersec.xjtu.edu.cn/info/1017/2212.htm",
    ),
    "全国大学生光电设计竞赛": Entry(
        official="https://gd.moocollege.com/",
    ),
    "全国大学生化工设计竞赛": Entry(
        official="https://iche.zju.edu.cn/",
    ),
    "全国大学生市场调查与分析大赛": Entry(
        reference="https://jwc.cufe.edu.cn/info/1101/8225.htm",
    ),
    "全国大学生机械创新设计大赛": Entry(
        official="https://umic.moocollege.com/",
    ),
    "中国大学生医学技术技能大赛": Entry(
        reference="https://lcyxy1.yangtzeu.edu.cn/info/1216/3458.htm",
    ),
    "两岸新锐设计竞赛·华灿奖": Entry(
        reference="https://jwc.zafu.edu.cn/info/1012/9943.htm",
    ),
    "中国高校计算机大赛": Entry(
        reference="https://jsjkx.wust.edu.cn/info/1821/38052.htm",
    ),
    "全国大学生金相技能大赛": Entry(
        reference="https://www.cmse.sdu.edu.cn/info/1630/28255.htm",
    ),
    "未来设计师·全国高校数字艺术设计大赛": Entry(
        official="https://www.ncda.org.cn/",
    ),
    "全国周培源大学生力学竞赛": Entry(
        prefer_reference=True,
        official="http://zpy.cstam.org.cn/index.aspx",
        reference="https://cxcyzx.neuq.edu.cn/info/1062/6179.htm",
    ),
    "“中国软件杯”大学生软件设计大赛": Entry(
        official="https://www.cnsoftbei.com/",
        reference="https://jwc.swjtu.edu.cn/vatuu/WebAction?newsId=7B02FB387DCB9620&setAction=newsDetail&viewType=web",
    ),
    "中美青年创客大赛": Entry(
        reference="https://www.jwc.ynu.edu.cn/info/1009/4292.htm",
    ),
    "“大唐杯”全国大学生新一代信息通信技术大赛": Entry(
        official="https://www.ksup.cn/",
    ),
    "华为ICT大赛": Entry(
        official="https://e.huawei.com/cn/talent/ict-academy/#/ict-contest",
        reference="https://jwc.hdu.edu.cn/2026/1020/c13482a301689/page.htm",
    ),
    "全国大学生物理实验竞赛": Entry(
        official="https://wlsycx.moocollege.com/",
        reference="https://aao.nuaa.edu.cn/2026/0301/c19003a393561/page.htm",
    ),
    "全国大学生水利创新设计大赛": Entry(
        reference="https://sczx.zua.edu.cn/info/1193/3397.htm",
    ),
    "全国大学生化工实验大赛": Entry(
        official="https://edu.cteic.com/match/app/main",
        reference="https://jwc.swfu.edu.cn/info/1461/9591.htm",
    ),
    "全国大学生化学实验创新设计大赛": Entry(
        official="https://cid.nju.edu.cn/",
    ),
    "全国大学生花园设计建造竞赛": Entry(
        reference="https://www.forestry.gov.cn/c/www/kjkjxw/692542.jhtml",
    ),
    "全国大学生物联网设计竞赛": Entry(
        official="https://iot.sjtu.edu.cn/",
        reference="https://seie.hit.edu.cn/2026/0511/c9232a391624/page.htm",
    ),
    "全国大学生统计建模大赛": Entry(
        official="https://www.ai-learning.net/",
        reference="https://sds.nau.edu.cn/2026/0311/c1015a154732/page.htm",
        alternate="https://stat.bnu.edu.cn/tzgg4/eb0fed179fe7481c97a7d8ff80c9d261.htm",
    ),
    "全国大学生基础医学创新研究暨实验设计论坛": Entry(
        reference="https://jwc.njucm.edu.cn/2026/0307/c4498a166142/page.htm",
    ),
    "全国本科院校税收风险管控案例大赛": Entry(
        official="https://ssfkds.moocollege.com/",
    ),
    "全国企业竞争模拟大赛": Entry(
        official="https://ibizsim.moocollege.com/",
    ),
    "全国高等院校数智化企业经营沙盘大赛": Entry(
        reference="https://cxcyzx.neuq.edu.cn/info/1062/6273.htm",
    ),
    "“科云杯”全国大学生财会职业能力大赛": Entry(
        prefer_reference=True,
        official="http://match.xmkeyun.com.cn/",
        reference="https://www.csust.edu.cn/jwc/info/1101/8152.htm",
    ),
    "全国职业院校技能大赛": Entry(
        official="https://www.vcsc.org.cn/",
        reference="https://www.sdpt.edu.cn/info/1042/23132.htm",
        alternate="https://www.moe.gov.cn/srcsite/A07/s7055/202608/t20260820_1447374.html",
    ),
    "全国大学生机器人大赛-RoboTac": Entry(
        prefer_reference=True,
        official="https://www.robotac.cn/",
        reference="https://cxcy.lzxk.edu.cn/info/1091/1868.htm",
        alternate="https://www.njit.edu.cn/info/1042/27980.htm",
    ),
    "世界技能大赛中国选拔赛": Entry(
        reference="https://chinajob.mohrss.gov.cn/h5/c/2026-10-22/625753.shtml",
        alternate="https://www.shnu.edu.cn/c4/0b/c16a836619/page.htm",
    ),
    "码蹄杯全国职业院校程序设计大赛": Entry(
        prefer_reference=True,
        official="https://matiji.net/matibei",
        reference="https://www.hbvtc.edu.cn/info/1093/25028.htm",
    ),
}

# 旧表转录错误。保持原 ID，以便旧收藏和详情链接仍然生效。
CORRECTIONS = {
    "全国本科院校税收风险管控赛例大赛": "全国本科院校税收风险管控案例大赛",
    "全国企业模拟竞赛大赛": "全国企业竞争模拟大赛",
    "全国大学生机器人大秦-RoboTac": "全国大学生机器人大赛-RoboTac",
}

# 平台可能在下一轮复用子域名。只在网址和提交期限均一致时使用同场参考资料。
# 以下页面包含主办方公告、合作方活动介绍及转载信息，不替代报名入口。
DEVPOST_REFERENCES = {
    ("https://cognizant-agenticweb.devpost.com/", "2027-01-11"):
        "https://www.cognizant.com/us/en/ai-lab/blog/open-agentic-web-challenge",
    ("https://twilio.devpost.com/", "2027-01-25"):
        "https://www.twilio.com/en-us/blog/developers/tutorials/building-blocks/getting-started-voice-ai",
    ("https://cloud9.devpost.com/", "2027-01-12"):
        "https://www.newswire.com/news/cloud9-and-jetbrains-renew-partnership-bringing-back-sky-s-the-limit-22880254",
    ("https://cosmohacks.devpost.com/", "2027-01-18"):
        "https://www.cosmohacks.com/",
    ("https://nebiusaibuilderhackathon.devpost.com/", "2027-03-11"):
        "https://luma.com/builders-ewq6",
    ("https://pico-space-program.devpost.com/", "2027-02-01"):
        "https://picospaceprogram.com/",
    ("https://syntax-hacks-2026.devpost.com/", "2027-01-17"):
        "https://www.syntaxhacks.org/",
    ("https://code-for-humanity.devpost.com/", "2027-01-15"):
        "https://earn.chainreactionglobal.com/o/code-for-humanity-nill-0drwac",
    ("https://learn-specs.devpost.com/", "2027-01-25"):
        "https://devgrantsdaily.com/items/2026-12-23-learn-ar-with-specs-round-3/",
}

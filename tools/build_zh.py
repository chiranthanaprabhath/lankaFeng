#!/usr/bin/env python3
"""Build the Chinese tour, destination and guide pages, plus sitemap.xml.

    python3 tools/build_zh.py        (run from anywhere; no dependencies)

The cards in zh/index.html are the single source for tour and destination text,
and zh/about.html supplies the header and footer. Edit those (or the TOURS /
DESTS / guide text below), re-run, and commit the result. Do not hand-edit
zh/tours/, zh/destinations/ or zh/travel-guide.html: they are overwritten.
"""
import datetime
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://lankafeng.com"
ORG = {"@id": f"{SITE}/#organization"}

# slug: (route used in the <title>, intro paragraph)
TOURS = {
    "shining-sri-lanka": ("狮子岩·康提·雅拉·加勒", "这条6天5晚的经典环线从品纳维拉大象孤儿院开始，第4天整天留给雅拉国家公园，最后乘海上火车回到科伦坡，并安排海滨海鲜大餐。适合第一次来斯里兰卡、想把经典景点一次走完的旅行者。"),
    "ceylon-signature": ("尼甘布·狮子岩·茶园·雅拉", "从离机场不远的海滨城市尼甘布出发，第3天专门留给高山茶园与茶厂，之后前往雅拉和南部海岸。适合喜欢锡兰红茶、想在茶山多停留一会儿的旅行者。"),
    "glamour-of-sri-lanka": ("尼甘布·狮子岩·佛牙寺·雅拉", "6天5晚，从尼甘布海滩直接前往狮子岩，第一天的停留点较少，节奏相对从容；随后参拜康提佛牙寺，在雅拉国家公园度过一整天，并品尝海滨海鲜。"),
    "ceylon-explorer": ("尼甘布·狮子岩·丹布勒·雅拉", "6天线路中亮点最多的一条，共10大亮点：第一天就串联尼甘布、品纳维拉大象孤儿院、狮子岩和丹布勒石窟寺。适合体力好、希望行程紧凑充实的旅行者。"),
    "heritage-and-horizon": ("狮子岩·丹布勒·康提·加勒", "以世界遗产为主线：狮子岩、丹布勒石窟寺、康提佛牙寺和加勒古堡都在行程之中，中间穿插高山茶园与雅拉Safari。适合对历史与佛教文化感兴趣的旅行者。"),
    "essential-ceylon": ("大象孤儿院·狮子岩·康提·雅拉", "从品纳维拉大象孤儿院出发，把狮子岩、丹布勒石窟寺、康提佛牙寺、茶园、雅拉Safari和加勒古堡浓缩在6天之内。适合带孩子、喜欢动物又不想错过文化景点的家庭。"),
    "crown-and-ocean": ("出海观鲸·狮子岩·雅拉·加勒", "6天线路中包含出海观鲸的一条：前半程走访狮子岩、丹布勒和康提，后半程在南部海岸看鲸、看高跷渔夫、看海龟。适合把海洋体验放在第一位的旅行者。"),
    "wonderful-ceylon": ("狮子岩·康提·茶园·加勒", "假期只有5天也能看到斯里兰卡的精华：狮子岩、丹布勒石窟寺、康提佛牙寺、高山茶园、加勒古堡和海上火车。行程不含雅拉Safari，因此路上更省时间。"),
    "a-ceylon-odyssey": ("狮子岩·康提·美蕊沙观鲸·加勒", "5天短途线路，在狮子岩、康提和茶园之后，清晨从美蕊沙出海观鲸，再去看高跷渔夫和加勒古堡。适合假期较短、但一定要看鲸鱼的旅行者。"),
    "kingdoms-clouds-and-coast": ("波隆纳鲁沃·霍顿平原·雅拉", "比经典环线走得更深：整天探访波隆纳鲁沃古城，在努沃勒埃利耶感受“小英格兰”，徒步霍顿平原的世界尽头，并在雅拉过夜，赶上清晨Safari。"),
    "cloud-forest-southern-coast": ("霍顿平原徒步·埃拉·雅拉", "以中部高地为重点：波隆纳鲁沃古城之后进入茶山，徒步霍顿平原世界尽头，途经拉瓦纳瀑布与埃拉山区，再下到雅拉和南部海岸。适合喜欢徒步与自然风光的旅行者。"),
    "sri-lanka-grand": ("环岛深度游·古城·茶山·观鲸", "我们最完整的一条线路：10天走遍文化三角区、中部茶山、雅拉国家公园和南部海岸，共12大亮点，包含霍顿平原徒步、美蕊沙观鲸和格雷戈里湖游船。每天的车程和景点安排都更宽松。"),
}

# slug: (word that marks a visit in an itinerary, other names people search for, title tail, tip)
DESTS = {
    "negombo": ("尼甘布", ["Negombo", "内贡博"], "海滩、鱼市场与荷兰运河", "尼甘布距离科伦坡国际机场很近，适合作为抵达后的第一站或离开前的最后一晚。鱼市场在清晨最热闹。"),
    "pinnawala": ("品纳维拉", ["Pinnawala Elephant Orphanage", "平纳瓦拉大象孤儿院", "平纳维拉"], "看大象洗澡与喂食", "大象每天会定时前往河边洗澡，具体时间以园方当天公布为准，建议提前到河边等候。请与大象保持距离，听从工作人员安排。"),
    "sigiriya": ("狮子岩", ["Sigiriya", "锡吉里耶", "西格利亚", "狮子岩古城"], "登顶、壁画与历史", "登顶需要爬一千多级台阶，建议清晨或傍晚前往，避开正午高温。请带足饮水、穿防滑的鞋子，天女壁画处禁止拍照。"),
    "kandy": ("康提", ["Temple of the Tooth", "Sri Dalada Maligawa", "佛牙寺", "康提"], "参拜、佛牙节与历史", "进入寺庙需脱鞋，衣着应遮住肩膀和膝盖，浅色衣服更合适。寺内每天早、中、晚有法会，傍晚的一场气氛最浓。"),
    "nuwara-eliya": ("努沃勒埃利耶", ["Nuwara Eliya", "努瓦拉埃利亚", "小英格兰"], "高山茶园、茶厂与红砖邮局", "这里海拔近1,900米，早晚明显比海边凉，请带一件外套。茶园里采茶工人较多的时间通常是上午。"),
    "horton-plains": ("霍顿平原", ["Horton Plains", "霍尔顿平原", "世界尽头", "World's End"], "世界尽头徒步", "环形步道全长约9公里，一般需要3小时左右。高原清晨很冷，请带保暖外套、防滑鞋和饮水。"),
    "galle": ("加勒", ["Galle Fort", "加勒古城", "高尔古城"], "城墙、灯塔与日落", "古堡面积不大，步行即可游览。傍晚沿城墙走到灯塔一带看日落，光线和温度都最舒服。"),
    "kosgoda": ("海龟", ["Kosgoda Turtle Hatchery", "科斯戈达海龟保护中心", "科斯格达"], "看小海龟放归大海", "请不要对海龟使用闪光灯，也不要随意触摸。小海龟是否放归取决于当天的孵化情况。"),
    "madu-river": ("马杜河", ["Madu River Safari", "Madu Ganga", "马度河", "马杜河红树林"], "红树林、肉桂岛与鱼疗", "船上遮阳有限，请带帽子、防晒霜和驱蚊液。上午或傍晚游船更凉爽，也更容易看到鸟类。"),
    "stilt-fishing": ("高跷渔夫", ["Stilt Fishermen", "高跷钓鱼", "科格勒", "韦利格默"], "最佳拍摄时间与地点", "日出和日落前后光线最好。如今不少渔夫会为游客摆拍，拍照前请先询问，通常需要付一点小费。"),
    "yala": ("雅拉", ["Yala National Park", "雅拉野生动物园", "雅拉Safari"], "看豹子与野象的Safari", "清晨和傍晚动物最活跃。公园部分区域在旱季（通常是9月至10月中旬）可能临时关闭，出行前请向我们确认。"),
    "minneriya": ("明内里亚", ["Minneriya National Park", "米内瑞亚国家公园", "大象聚会"], "观看野象大聚会", "象群大多在下午走到水库边，因此下午Safari更容易看到大象聚会。目前没有固定线路包含这里，可在定制行程时加入。"),
    "anuradhapura": ("阿努拉德普勒", ["Anuradhapura", "阿努拉达普拉", "阿努拉德普勒古城"], "圣菩提树与巨型佛塔", "遗址分布很广，建议预留半天以上。进入佛塔和圣菩提树区域需脱鞋并着装得体，白天地面很烫，可带一双袜子。"),
    "polonnaruwa": ("波隆纳鲁沃", ["Polonnaruwa", "波隆纳鲁瓦", "波罗纳鲁沃"], "伽尔寺石佛与王宫遗址", "遗址之间有一定距离，可以骑车或乘车游览。与佛像合影时请不要背对佛像，这在当地被视为不敬。"),
    "ambalangoda": ("安巴兰戈达", ["Ambalangoda", "斯里兰卡面具", "魔鬼面具"], "传统面具作坊与博物馆", "手工面具是很有特色的伴手礼，购买时可以请匠人讲解图案的含义。目前没有固定线路包含这里，可在定制行程时加入。"),
    "dambulla": ("丹布勒", ["Dambulla Cave Temple", "丹布拉石窟寺", "黄金寺"], "石窟佛像与古代壁画", "前往石窟需要步行上一段台阶。入寺需脱鞋，衣着应遮住肩膀和膝盖。这里离狮子岩很近，常安排在同一天。"),
}

ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>'


def esc(text):
    return html.escape(text, quote=True)


def grab(pattern, text):
    m = re.search(pattern, text, re.S)
    if not m:
        raise SystemExit(f"Could not find {pattern!r} in the source page")
    return m[1].strip()


def plain(text):
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<svg.*?</svg>", "", text, flags=re.S))).strip()


def images(text):
    out = []
    for tag in re.findall(r"<img[^>]*>", text):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        out.append({"src": a["src"].replace("../", "/"), "alt": html.unescape(a["alt"]), "w": a["width"], "h": a["height"]})
    return out


def read_source():
    src = (ROOT / "zh/index.html").read_text("utf-8")
    tours, dests = {}, {}
    for kind, slug, card in re.findall(r'<article class="(?:dcard|tcard pcard)" id="(dest|tour)-([^"]+)"(.*?)</article>', src, re.S):
        name = plain(grab(r'<h3 class="[dt]card__name">(.*?)</h3>', card))
        place = plain(grab(r'class="tcard__place">(.*?)</p>', card))
        if kind == "dest":
            more = grab(r"<summary>.*?</summary>(.*?)</details>", card)
            dests[slug] = {
                "slug": slug, "name": name, "place": place, "imgs": images(card),
                "lead": plain(grab(r'class="dcard__lead">(.*?)</p>', card)),
                "paras": [plain(p) for p in re.findall(r"<p>(.*?)</p>", more, re.S)],
            }
        else:
            days = re.findall(r'<li><span class="label">(.*?)</span><div><strong>(.*?)</strong><p>(.*?)</p>', card, re.S)
            en, _, sub = plain(grab(r'class="pcard__zh"[^>]*>(.*?)</p>', card)).partition(" · ")
            tours[slug] = {
                "slug": slug, "name": name, "place": place, "imgs": images(card), "en": en, "sub": sub,
                "kind": plain(grab(r'class="tcard__kind">(.*?)</span>', card)),
                "highlights": plain(grab(r"<span>(\d+大亮点)</span>", card)),
                "days": [tuple(plain(x) for x in d) for d in days],
                "poster": grab(r'class="pcard__poster" href="([^"]+)"', card).replace("../", "/"),
            }
    if set(tours) != set(TOURS) or set(dests) != set(DESTS):
        raise SystemExit("Cards in zh/index.html and TOURS/DESTS in this script do not match: "
                         f"{set(tours) ^ set(TOURS)} {set(dests) ^ set(DESTS)}")
    return tours, dests


def layout(path, title, desc, body, graph, image, crumbs, english=None, solid=False):
    """Wrap body in the shared header/footer. crumbs: [(name, path)], ending with this page."""
    shell = (ROOT / "zh/about.html").read_text("utf-8").replace("../assets/", "/assets/").replace(' aria-current="page"', "")
    header = grab(r"(<header.*?</header>)", shell)
    footer = grab(r"(<footer.*</footer>)", shell)
    en = english or "/"
    header, footer = (re.sub(r'href="/about"( lang="en")', rf'href="{en}"\1', x) for x in (header, footer))
    section = "/zh/tours/" if path.startswith("/zh/tours/") else "/zh/destinations/" if path.startswith("/zh/destinations/") else path
    header = header.replace(f'<a href="{section}">', f'<a href="{section}" aria-current="page">', 1)
    if solid:
        header = header.replace('data-header="photo"', 'data-header="solid"')
    url = SITE + path
    alts = [("zh-CN", url), ("zh-Hans", url)]
    if english:
        alts += [("en", SITE + english), ("x-default", SITE + english)]
    page = {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc, "inLanguage": "zh-CN",
            "isPartOf": {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": "Lanka Wind"},
            "about": ORG, "primaryImageOfPage": SITE + image, "breadcrumb": {"@id": url + "#breadcrumb"}}
    trail = {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": SITE + p} for i, (n, p) in enumerate(crumbs, 1)]}
    org = {"@type": "TravelAgency", **ORG, "name": "Lanka Wind", "url": f"{SITE}/", "logo": f"{SITE}/assets/img/logo-square.png",
           "telephone": "+94704286156", "email": "lankanfeng@gmail.com",
           "address": {"@type": "PostalAddress", "streetAddress": "108/C, 2 Pansilgoda", "addressLocality": "Minuwangoda", "addressCountry": "LK"}}
    ld = json.dumps({"@context": "https://schema.org", "@graph": [org, page, trail, *graph]}, ensure_ascii=False).replace("</", "<\\/")
    t, d, img = esc(title), esc(desc), SITE + image
    links = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{u}" />' for l, u in alts)
    out = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<!-- Built by tools/build_zh.py: edit the source there, not this file -->
<meta name="renderer" content="webkit" />
<meta http-equiv="Cache-Control" content="no-transform" />
<meta http-equiv="Cache-Control" content="no-siteapp" />
<meta name="applicable-device" content="pc,mobile" />
<title>{t}</title>
<meta name="description" content="{d}" />
<meta name="robots" content="index, follow, max-image-preview:large" />
<link rel="canonical" href="{url}" />
{links}
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Lanka Wind 斯里兰卡旅游" />
<meta property="og:locale" content="zh_CN" />
<meta property="og:url" content="{url}" />
<meta property="og:title" content="{t}" />
<meta property="og:description" content="{d}" />
<meta property="og:image" content="{img}" />
<meta name="twitter:card" content="summary_large_image" />
<meta itemprop="name" content="{t}" />
<meta itemprop="description" content="{d}" />
<meta itemprop="image" content="{img}" />
<meta name="theme-color" content="#101412" />
<link rel="icon" type="image/png" href="/assets/img/favicon.png" />
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png" />
<link rel="stylesheet" href="/assets/css/fonts.css" />
<link rel="stylesheet" href="/assets/css/tokens.css" />
<link rel="stylesheet" href="/assets/css/site.css" />
<link rel="stylesheet" href="/assets/css/pages.css" />
<script type="application/ld+json">
{ld}
</script>
</head>
<body itemscope itemtype="https://schema.org/WebPage">
<a class="skip" href="#main">跳至正文</a>

{header}

<main id="main">
{body}
</main>

{footer}

<div class="toast" role="status" aria-live="polite" hidden></div>
<script src="/assets/js/main.js" defer></script>
</body>
</html>
"""
    target = ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ".html"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out, "utf-8")


def crumb_nav(crumbs):
    parts = [f'<a href="{p}">{esc(n)}</a><span aria-hidden="true">/</span>' for n, p in crumbs[:-1]]
    return f'<nav class="crumbs" aria-label="面包屑导航">{"".join(parts)}<span aria-current="page">{esc(crumbs[-1][0])}</span></nav>'


def hero(img, h1, crumbs, facts):
    items = "".join(f'<li><span class="label">{esc(k)}</span>{esc(v)}</li>' for k, v in facts)
    return f"""<section class="thero on-photo" aria-labelledby="page-title">
  <img class="thero__img" src="{img['src']}" alt="{esc(img['alt'])}" width="{img['w']}" height="{img['h']}" fetchpriority="high" decoding="async" />
  <div class="container thero__inner">
    {crumb_nav(crumbs)}
    <h1 id="page-title">{esc(h1)}</h1>
    <ul class="thero__facts">{items}</ul>
  </div>
</section>"""


def tour_card(t, level="h3"):
    img = t["imgs"][0]
    return f"""<article class="tcard">
  <div class="tcard__media"><img src="{img['src']}" alt="{esc(img['alt'])}" width="{img['w']}" height="{img['h']}" loading="lazy" decoding="async" /><span class="tcard__kind">{esc(t['kind'])}</span></div>
  <div class="tcard__body">
    <p class="tcard__place">{esc(t['place'])}</p>
    <{level} class="tcard__name"><a href="/zh/tours/{t['slug']}">{esc(t['name'])}</a></{level}>
    <p class="pcard__zh">{esc(TOURS[t['slug']][0])}</p>
    <p class="tcard__facts"><span>{len(t['days'])}天</span><span>{esc(t['highlights'])}</span><span>私家包车 + 司机导游</span></p>
  </div>
</article>"""


def dest_card(d, level="h2"):
    img = d["imgs"][0]
    return f"""<article class="dcard">
  <a class="dcard__media" href="/zh/destinations/{d['slug']}" tabindex="-1" aria-hidden="true"><img src="{img['src']}" alt="{esc(img['alt'])}" width="{img['w']}" height="{img['h']}" loading="lazy" decoding="async" /></a>
  <div class="dcard__body">
    <p class="tcard__place">{esc(d['place'])}</p>
    <{level} class="dcard__name"><a href="/zh/destinations/{d['slug']}">{esc(d['name'])}</a></{level}>
    <p class="dcard__lead">{esc(d['lead'])}</p>
  </div>
</article>"""


def enquiry(text):
    return f"""<aside class="tour__aside" aria-label="咨询行程">
      <div class="bookcard">
        <p class="bookcard__price">欢迎咨询</p>
        <p>{esc(text)}</p>
        <a class="btn btn--dark btn--block" href="/zh/contact">咨询行程与报价</a>
        <p class="bookcard__fine">电话 <a href="tel:+94704286156">+94 70 428 6156</a><br />邮箱 <a href="mailto:lankanfeng@gmail.com">lankanfeng@gmail.com</a></p>
      </div>
    </aside>"""


def grid(title, cards, cls="tgrid"):
    return f"""<section class="section section--flush-top" aria-labelledby="more-title">
  <div class="container">
    <div class="shead"><h2 id="more-title">{esc(title)}</h2></div>
    <div class="{cls}">
{chr(10).join(cards)}
    </div>
  </div>
</section>"""


def visits(tour, slug):
    """Days of a tour that stop at a destination."""
    return [d for d in tour["days"] if DESTS[slug][0] in d[1] + d[2]]


def build_tours(tours, dests):
    home, hub = ("首页", "/zh/"), ("斯里兰卡旅游线路", "/zh/tours/")
    for slug, t in tours.items():
        route, intro = TOURS[slug]
        n, path = len(t["days"]), f"/zh/tours/{slug}"
        names = route.split("·")
        route_html = "".join(f'<span class="nb">{esc(x)}{"·" if x is not names[-1] else ""}</span>' for x in names)
        crumbs = [home, hub, (t["name"], path)]
        stops = [d for s, d in dests.items() if visits(t, s)]
        days = "\n".join(f'<li><span class="label">{esc(a)}</span><div><h3>{esc(b)}</h3><p>{esc(c)}</p></div></li>' for a, b, c in t["days"])
        stop_links = "".join(f'<li><a href="/zh/destinations/{d["slug"]}">{esc(d["name"])}</a></li>' for d in stops)
        same = [x for x in tours.values() if x["slug"] != slug]
        same.sort(key=lambda x: abs(len(x["days"]) - n))
        at = list(tours).index(slug)  # rotate so every tour gets linked, not just the first few
        near = [x for x in same if len(x["days"]) == n] or same
        near = near[at % len(near):] + near[:at % len(near)]
        more = (near + [x for x in same if x not in near])[:3]
        body = f"""{hero(t['imgs'][0], t['name'], crumbs, [("天数", f"{n}天"), ("路线", t['place']), ("行程", t['highlights']), ("用车", "私家包车 + 司机导游")])}

<section class="section" aria-label="行程详情">
  <div class="container tour">
    <div class="tour__main">
      <div class="prose">
        <h2>{n}天斯里兰卡行程：{route_html}</h2>
        <p>{esc(intro)}</p>
        <p>全程私家包车，由斯里兰卡本地司机导游陪同。这条线路可以按您的航班、同行人数和兴趣调整。</p>
      </div>
      <div class="itinerary">
        <h2>每日行程安排</h2>
        <ol class="dayplan">
{days}
        </ol>
      </div>
      <div class="prose">
        <h2>途经景点攻略</h2>
        <ul>{stop_links}</ul>
        <p>出发前可以先看看<a href="/zh/travel-guide">斯里兰卡旅行攻略</a>，了解签证、季节和着装。</p>
      </div>
      <a href="{t['poster']}" target="_blank" rel="noopener"><img class="poster" src="{t['poster']}" alt="{esc(t['name'])}{n}天行程海报" {size(t['poster'])} loading="lazy" decoding="async" /></a>
    </div>
    {enquiry(f"告诉我们出发日期和人数，我们会为“{t['name']}”提供行程建议和报价。")}
  </div>
</section>

{grid("其他斯里兰卡线路", [tour_card(x) for x in more])}"""
        graph = [{"@type": "TouristTrip", "@id": SITE + path, "url": SITE + path, "name": f"{t['name']}（{n}天斯里兰卡私人定制游）",
                  "alternateName": t["en"], "description": intro, "inLanguage": "zh-CN",
                  "image": [SITE + t["imgs"][0]["src"], SITE + t["poster"]], "provider": ORG,
                  "itinerary": {"@type": "ItemList", "numberOfItems": n, "itemListElement": [
                      {"@type": "ListItem", "position": i, "item": {"@type": "TouristAttraction", "name": f"{a}：{b}", "description": c}}
                      for i, (a, b, c) in enumerate(t["days"], 1)]}}]
        layout(path, f"斯里兰卡{n}天行程：{route} - {t['name']} | Lanka Wind",
               f"{t['name']}：{n}天斯里兰卡私人定制包车游，{t['place'].replace(' ', '')}，途经{'、'.join(d['name'] for d in stops[:6])}。查看每日行程安排。",
               body, graph, t["imgs"][0]["src"], crumbs)

    groups = [("5天短途线路", lambda n: n == 5), ("6天经典线路", lambda n: n == 6), ("10天深度环岛", lambda n: n > 6)]
    sections = "\n".join(f"""<section class="section section--flush-top">
  <div class="container">
    <div class="shead"><h2>{g}</h2></div>
    <div class="tgrid">
{chr(10).join(tour_card(t) for t in tours.values() if test(len(t['days'])))}
    </div>
  </div>
</section>""" for g, test in groups)
    crumbs = [home, hub]
    body = f"""<section class="container phead" aria-labelledby="page-title">
  <p class="label">12条线路 · 5至10天</p>
  <h1 id="page-title">斯里兰卡旅游线路</h1>
  <p>按天数挑选适合您的斯里兰卡行程。每条线路都是私人定制，全程私家包车，由斯里兰卡本地司机导游陪同。假期较短可选5天，第一次来多数人选6天，想环岛慢慢走就选10天。</p>
</section>
{sections}"""
    graph = [{"@type": "ItemList", "name": "斯里兰卡旅游线路", "numberOfItems": len(tours), "itemListElement": [
        {"@type": "ListItem", "position": i, "name": t["name"], "url": f"{SITE}/zh/tours/{s}"} for i, (s, t) in enumerate(tours.items(), 1)]}]
    layout("/zh/tours/", "斯里兰卡旅游线路：5天、6天、10天包车行程 | Lanka Wind",
           "12条斯里兰卡私人定制线路，5天、6天和10天行程任选：狮子岩、康提佛牙寺、高山茶园、雅拉Safari、加勒古堡、美蕊沙观鲸，全程私家包车。",
           body, graph, "/assets/img/og-image.jpg", crumbs, english="/tours", solid=True)


def build_dests(tours, dests):
    home, hub = ("首页", "/zh/"), ("斯里兰卡景点", "/zh/destinations/")
    order = list(dests.values())
    for i, (slug, d) in enumerate(dests.items()):
        _, names, tail, tip = DESTS[slug]
        path = f"/zh/destinations/{slug}"
        crumbs = [home, hub, (d["name"], path)]
        going = [(t, visits(t, slug)) for t in tours.values()]
        going = [(t, v) for t, v in going if v]
        paras = "\n".join(f"<p>{esc(p)}</p>" for p in d["paras"])
        photos = "\n".join(f'<img src="{p["src"]}" alt="{esc(p["alt"])}" width="{p["w"]}" height="{p["h"]}" loading="lazy" decoding="async" />' for p in d["imgs"][1:])
        photos = f'<div class="photos">{photos}</div>' if photos else ""
        if going:
            rows = "\n".join(f'<li><a href="/zh/tours/{t["slug"]}">{esc(t["name"])}（{len(t["days"])}天）</a>：{esc(v[0][0])}，{esc(v[0][2])}</li>' for t, v in going)
            plan = f"<h2>包含{esc(d['name'])}的线路</h2>\n<ul>{rows}</ul>"
        else:
            plan = f'<h2>如何安排{esc(d["name"])}</h2>\n<p>{esc(d["name"])}可以加入任意一条<a href="/zh/tours/">斯里兰卡旅游线路</a>，也可以<a href="/zh/contact">联系我们</a>单独定制。</p>'
        facts = [("地区", f"斯里兰卡{d['place']}"), ("英文名", names[0]), ("线路", f"{len(going)}条线路包含" if going else "可定制加入")]
        near = [order[(i + k) % len(order)] for k in (1, 2, 3)]
        body = f"""{hero(d['imgs'][0], d['name'], crumbs, facts)}

<section class="section" aria-label="景点介绍">
  <div class="container tour">
    <div class="tour__main">
      <div class="prose">
        <h2>{esc(d['name'])}{'' if tail.startswith('看') or tail.startswith('观看') else '：'}{esc(tail)}</h2>
        <p>{esc(d['lead'])}</p>
        {paras}
        <p>常见译名：{esc('、'.join(names))}。</p>
      </div>
      {photos}
      <div class="prose">
        <h2>游览小贴士</h2>
        <p>{esc(tip)}</p>
        {plan}
      </div>
    </div>
    {enquiry(f"想去{d['name']}？告诉我们您的日期和人数，我们为您安排私家包车行程。")}
  </div>
</section>

{grid("更多斯里兰卡景点", [dest_card(x, "h3") for x in near], "tgrid dgrid")}"""
        graph = [{"@type": "TouristAttraction", "@id": SITE + path + "#place", "name": d["name"], "alternateName": names, "url": SITE + path,
                  "description": d["lead"], "image": [SITE + p["src"] for p in d["imgs"]],
                  "address": {"@type": "PostalAddress", "addressRegion": d["place"], "addressCountry": "LK"}}]
        layout(path, f"{d['name']}攻略：{tail} - 斯里兰卡景点 | Lanka Wind",
               f"{d['name']}（{names[0]}）旅游攻略：{d['lead'][:58].rstrip('，、。；')}。附游览小贴士和包车线路。",
               body, graph, d["imgs"][0]["src"], crumbs)

    body = f"""<section class="container phead" aria-labelledby="page-title">
  <p class="label">16个目的地</p>
  <h1 id="page-title">斯里兰卡必去景点</h1>
  <p>古城遗址、佛教圣地、高山茶园、野生动物和南部海岸。点开任意景点，查看历史、看点、游览小贴士，以及包含它的线路。</p>
</section>
<section class="section section--flush-top" aria-label="景点列表">
  <div class="container tgrid dgrid">
{chr(10).join(dest_card(d) for d in dests.values())}
  </div>
</section>"""
    graph = [{"@type": "ItemList", "name": "斯里兰卡必去景点", "numberOfItems": len(dests), "itemListElement": [
        {"@type": "ListItem", "position": i, "name": d["name"], "url": f"{SITE}/zh/destinations/{s}"} for i, (s, d) in enumerate(dests.items(), 1)]}]
    layout("/zh/destinations/", "斯里兰卡必去景点：16个目的地攻略 | Lanka Wind",
           "斯里兰卡旅游景点大全：狮子岩、康提佛牙寺、努沃勒埃利耶、霍顿平原、加勒古堡、雅拉国家公园、高跷渔夫等16个目的地的看点与小贴士。",
           body, graph, "/assets/img/og-image.jpg", [home, hub], solid=True)


def build_guide():
    path = "/zh/travel-guide"
    crumbs = [("首页", "/zh/"), ("斯里兰卡旅行攻略", path)]
    img = {"src": "/assets/img/gallery/tea-estates-3.jpg", "alt": "斯里兰卡努沃勒埃利耶连绵起伏的茶园", "w": "2000", "h": "1333"}
    body = f"""{hero(img, "斯里兰卡旅行攻略", crumbs, [("时差", "比北京时间晚2.5小时"), ("货币", "斯里兰卡卢比（LKR）"), ("电压", "230V")])}

<section class="section" aria-label="攻略正文">
  <div class="container tour">
    <div class="tour__main">
      <div class="prose">
        <h2>中国公民去斯里兰卡需要签证吗？</h2>
        <p>需要在出发前申请电子旅行许可（ETA）。自2026年5月起，斯里兰卡对包括中国在内的约40个国家的游客免收ETA费用，但免费不等于免签，仍然要提前在网上提交申请。</p>
        <p>该政策有期限，也可能调整。请在订票前到斯里兰卡官方网站 <a href="https://www.eta.gov.lk/" rel="noopener" target="_blank">eta.gov.lk</a> 确认最新要求，并留意名称相似的代办网站。</p>
      </div>
      <div class="prose">
        <h2>斯里兰卡什么时候去最好？</h2>
        <p>斯里兰卡全年都可以旅行，但东西海岸的雨季正好相反，选对月份很重要：</p>
        <ul>
          <li><strong>12月至次年3月：</strong>西部、南部海岸和中部茶山天气最好，适合<a href="/zh/destinations/galle">加勒古堡</a>、海滩和经典环线，也是旺季，春节期间请尽早预订。</li>
          <li><strong>11月至次年4月：</strong>南部美蕊沙的观鲸季。想看鲸鱼可选<a href="/zh/tours/crown-and-ocean">王冠与海洋之旅</a>或<a href="/zh/tours/a-ceylon-odyssey">锡兰奥德赛</a>。</li>
          <li><strong>5月至9月：</strong>东海岸（亭可马里一带）进入旱季；西南部雨水较多，但通常不会整天下雨。</li>
          <li><strong>7月至9月：</strong><a href="/zh/destinations/minneriya">明内里亚</a>的野象聚会进入高峰；康提佛牙节在7月或8月举行。</li>
        </ul>
      </div>
      <div class="prose">
        <h2>去斯里兰卡玩几天合适？</h2>
        <ul>
          <li><strong>5天：</strong>狮子岩、康提、茶园和加勒，适合短假期。参考<a href="/zh/tours/wonderful-ceylon">奇妙锡兰</a>。</li>
          <li><strong>6天：</strong>在5天的基础上加入雅拉Safari，最适合第一次来的旅行者。参考<a href="/zh/tours/shining-sri-lanka">闪耀斯里兰卡</a>。</li>
          <li><strong>10天：</strong>加入古城、霍顿平原徒步和观鲸，节奏更从容。参考<a href="/zh/tours/sri-lanka-grand">斯里兰卡全景之旅</a>。</li>
        </ul>
        <p>全部行程请看<a href="/zh/tours/">斯里兰卡旅游线路</a>。</p>
      </div>
      <div class="prose">
        <h2>为什么很多人选择包车？</h2>
        <p>斯里兰卡景点之间多为山路和乡村公路，距离不长但车速不快。包车可以随时停车拍照，按自己的节奏调整行程，也省去带行李换乘的麻烦。经典的海上火车可以安排在行程中单独体验。</p>
      </div>
      <div class="prose">
        <h2>寺庙着装与礼仪</h2>
        <ul>
          <li>进入寺庙前要脱鞋、摘帽，衣着应遮住肩膀和膝盖。</li>
          <li>与佛像合影时不要背对佛像，也不要触摸或攀爬。</li>
          <li>拍摄当地人之前先征得同意。</li>
        </ul>
      </div>
      <div class="prose">
        <h2>行李、插座与货币</h2>
        <ul>
          <li>插座多为英式三方孔和圆孔，与中国插头不同，请带转换插头。</li>
          <li>海边炎热，茶山早晚偏凉，除夏装外请带一件外套。</li>
          <li>防晒霜、驱蚊液和防滑的鞋子都很实用。</li>
          <li>小店和市场多用现金，可在机场或银行兑换少量卢比。</li>
        </ul>
      </div>
      <div class="prose">
        <h2>第一次去，哪些景点不能错过？</h2>
        <p><a href="/zh/destinations/sigiriya">狮子岩</a>、<a href="/zh/destinations/kandy">康提佛牙寺</a>、<a href="/zh/destinations/nuwara-eliya">努沃勒埃利耶茶园</a>、<a href="/zh/destinations/yala">雅拉国家公园</a>和<a href="/zh/destinations/stilt-fishing">高跷渔夫</a>。更多请看<a href="/zh/destinations/">斯里兰卡必去景点</a>。</p>
      </div>
    </div>
    {enquiry("不确定怎么安排？告诉我们您的假期和兴趣，我们为您设计行程。")}
  </div>
</section>"""
    graph = [{"@type": "Article", "headline": "斯里兰卡旅行攻略：签证、最佳季节与行程天数", "inLanguage": "zh-CN", "image": SITE + img["src"],
              "datePublished": "2026-12-30", "author": ORG, "publisher": ORG, "mainEntityOfPage": {"@id": SITE + path + "#webpage"}}]
    layout(path, "斯里兰卡旅游攻略：签证、最佳季节、行程天数 | Lanka Wind",
           "斯里兰卡旅游攻略：中国公民签证（ETA）、最佳旅行时间、玩几天合适、包车、寺庙着装、插座与货币，出发前一次看懂。",
           body, graph, img["src"], crumbs)


def size(src):
    """width/height attributes of a JPEG, read from its frame header."""
    data = (ROOT / src.lstrip("/")).read_bytes()
    i = 2
    while i < len(data):
        marker, length = data[i + 1], int.from_bytes(data[i + 2:i + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return f'width="{int.from_bytes(data[i + 7:i + 9], "big")}" height="{int.from_bytes(data[i + 5:i + 7], "big")}"'
        i += 2 + length
    raise SystemExit(f"Cannot read the size of {src}")


def last_changed(file):
    git = lambda *a: subprocess.run(["git", *a, "--", str(file)], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return datetime.date.today().isoformat() if git("status", "--porcelain") else git("log", "-1", "--format=%cs")


def build_sitemap():
    rows = []
    for f in sorted([*ROOT.glob("*.html"), *ROOT.glob("zh/**/*.html")]):
        text = f.read_text("utf-8")
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon:  # 404.html
            continue
        alts = re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', text)
        alts = alts if len({u for _, u in alts}) > 1 else []
        links = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{u}" />' for l, u in alts)
        rows.append(f"  <url>\n    <loc>{canon[1]}</loc>\n    <lastmod>{last_changed(f)}</lastmod>{links}\n  </url>")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                      'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n", "utf-8")
    return len(rows)


if __name__ == "__main__":
    tours, dests = read_source()
    build_tours(tours, dests)
    build_dests(tours, dests)
    build_guide()
    print(f"{len(tours)} tours, {len(dests)} destinations, {build_sitemap()} URLs in sitemap.xml")

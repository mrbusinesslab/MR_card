import os
import json
import hashlib
from difflib import SequenceMatcher
from datetime import date
from html import escape
from urllib.parse import quote, unquote
from urllib.request import Request, urlopen
from flask import Flask, request, abort, redirect

from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage,
    FlexMessage,
    FlexContainer,
    QuickReply,
    QuickReplyItem,
    MessageAction
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent

app = Flask(__name__)

configuration = Configuration(access_token=os.getenv('LINE_CHANNEL_ACCESS_TOKEN'))
handler = WebhookHandler(os.getenv('LINE_CHANNEL_SECRET'))

ANALYTICS_ENDPOINT = "https://packaiwgsswrjvxdsejw.supabase.co/functions/v1/card-analytics"
TRACKING_BASE_URL = os.getenv("TRACKING_BASE_URL", "https://mr-6c1r.onrender.com")

CASE_LIST = [
    {"case":"case1_小如如","num":1,"keyword":"小如如","alt":"小如如｜MR.主理人","name_keywords":["小如如","潘昱如","潘 昱如"],"industry_keywords":["顧問","建築組","個人服務","美容美體","如妍美學","MN13"]},
    {"case":"case2_鍾師富","num":2,"keyword":"鍾師富","alt":"鍾師富｜詠順工程行老闆","name_keywords":["鍾師富","鍾一德","鍾 一德"],"industry_keywords":["建築組","防水","防風雨","抓漏","詠順工程行"]},
    {"case":"case3_emma","num":3,"keyword":"emma","alt":"Emma｜大象木地板","name_keywords":["emma","Emma","吳玫勳","吳 玫勳","大象木地板"],"industry_keywords":["建築組","地板","大象木地板","廣德地板企業有限公司"]},
    {"case":"case4_傑哥","num":4,"keyword":"傑哥","alt":"蘇祺傑｜傑出油漆工程行","name_keywords":["傑哥","蘇祺傑","蘇 祺傑"],"industry_keywords":["建築組","油漆","粉刷師","裝飾師","傑出油漆"]},
    {"case":"case5_一昌","num":5,"keyword":"一昌","alt":"蔡一昌｜平衡之道-財務規劃師","name_keywords":["一昌","蔡一昌","蔡 一昌"],"industry_keywords":["房地產服務","房地產投資","財務規劃","金融","富屋"]},
    {"case":"case6_寧寧","num":6,"keyword":"寧寧","alt":"寧寧｜雅如詩品牌經營人","name_keywords":["寧寧","吳芷寧","吳 芷寧"],"industry_keywords":["個人服務","頭皮理療","SPA","雅如詩","森莫"]},
    {"case":"case7_雙雙","num":7,"keyword":"雙雙","alt":"品雙｜葡眾健康顧問","name_keywords":["雙雙","高品雙","高 品雙"],"industry_keywords":["健康","保健","保健品","葡眾企業股份有限公司"]},
    {"case":"case8_林威","num":8,"keyword":"林威","alt":"林威｜amomris業務經理","name_keywords":["林威"],"industry_keywords":["健康","保健食品","amomris","Amomris"]},
    {"case":"case9_昺諺","num":9,"keyword":"昺諺","alt":"賴昺諺｜兆朋工程","name_keywords":["昺諺","賴昺諺","賴 昺諺"],"industry_keywords":["建築組","裝修","改造","清運","兆朋工程股份有限公司"]},
    {"case":"case10_竹勝","num":10,"keyword":"竹勝","alt":"周竹勝｜Paradiso爬樓梯創辦人","name_keywords":["竹勝","周竹勝","周 竹勝"],"industry_keywords":["食品&飲料","餐飲服務","爬樓梯","必昇有限公司"]},
    {"case":"case11_耀宗","num":11,"keyword":"耀宗","alt":"王耀宗｜健康管理顧問","name_keywords":["耀宗","王耀宗","王 耀宗"],"industry_keywords":["健康","保健品","蘆薈汁","永久產品公司"]},
    {"case":"case12_凱程","num":12,"keyword":"凱程","alt":"阮凱程｜耕家實業公司經理","name_keywords":["凱程","阮凱程","阮 凱程"],"industry_keywords":["建築組","裝修","改造","裝潢","耕家"]},
    {"case":"case13_致為","num":13,"keyword":"致為","alt":"黃致為｜蒔旭科技","name_keywords":["致為","小捲","黃致為","黃 致為"],"industry_keywords":["電腦&程式設計","資訊科技顧問","蒔旭有限公司"]},
    {"case":"case14_一晉","num":14,"keyword":"一晉","alt":"邱一晉｜尚晉通信","name_keywords":["一晉","邱一晉","邱 一晉"],"industry_keywords":["建築組","電工","電工-商業","尚晉通科技企業社"]},
    {"case":"case16_齊齊","num":16,"keyword":"齊齊","alt":"游宛齊｜馬鹿整合廣告","name_keywords":["齊齊","游宛齊","游 宛齊"],"industry_keywords":["廣告&行銷","廣告招牌輸出","馬鹿整合廣告股份有限公司"]},
    {"case":"case17_重凱","num":17,"keyword":"重凱","alt":"王重凱｜鉅沅管理顧問","name_keywords":["重凱","王重凱","王 重凱"],"industry_keywords":["金融&保險","金融投資","金融","鉅沅管理顧問有限公司"]},
    {"case":"case18_煒達","num":18,"keyword":"煒達","alt":"劉煒達｜亞森銧國際法律事務所 所長","name_keywords":["煒達","劉煒達","劉 煒達"],"industry_keywords":["律師","法律","企業法律顧問","企業法務","勞資","亞森銧國際法律事務所","NL企基顧問"],"draft":True},
    {"case":"case20_灃益","num":20,"keyword":"灃益","alt":"巫灃益｜安美潔有限公司","name_keywords":["灃益","巫灃益","巫 灃益"],"industry_keywords":["企業清潔用品","清潔用品","紙品耗材","工具設備","企業採購","耗材採購","安美潔","安美潔有限公司"]},
    {"case":"case21_信綜","num":21,"keyword":"信綜","alt":"賴信綜｜悠始嚴選","name_keywords":["信綜","賴信綜","賴 信綜"],"industry_keywords":["辦公家具","人體工學椅","辦公空間規劃","悠始嚴選","GOODSHIT"],"draft":True},
    {"case":"case22_美儀","num":22,"keyword":"美儀","alt":"何美儀｜可堤那窗藝設計","name_keywords":["美儀","何美儀","何 美儀"],"industry_keywords":["窗簾","百葉窗","窗飾","可堤那"],"draft":True,"liff_preview":True},
    {"case":"case25_奕訢","num":25,"keyword":"奕訢","alt":"陳奕訢｜傑詩室內設計","name_keywords":["奕訢","陳奕訢","陳 奕訢"],"industry_keywords":["室內設計","住宅設計","裝修","傑詩"],"draft":True,"liff_preview":True},
    {"case":"case26_coco","num":26,"keyword":"coco","alt":"林晁儀｜謦暉音響","name_keywords":["coco","林晁儀","林 晁儀"],"industry_keywords":["活動音響","燈光舞台","謦暉音響"],"liff_preview":True},
    {"case":"case27_duke","num":27,"keyword":"duke","alt":"林士庭 Duke｜堅果創意","name_keywords":["duke","Duke","林士庭","林 士庭"],"industry_keywords":["堅果創意","路遙圓創","心痛扭蛋機","品牌行銷","設計師玩具"],"liff_preview":True},
    {"case":"case28_念誠","num":28,"keyword":"念誠","alt":"吳念誠（松鼠）｜羚煜科技","name_keywords":["念誠","吳念誠","吳 念誠","松鼠"],"industry_keywords":["羚煜科技","軟體開發","網站開發","App 開發","UI/UX"],"liff_preview":True},
]

DEMO_KEYWORDS=["小如如","寧寧","鍾師富","傑哥","林威","竹勝"]
RECENTLY_ADDED_COUNT=2
CATEGORY_QUICK_REPLIES=[("建築組","建築組"),("健康","健康"),("美業","個人服務"),("食品飲料","食品&飲料"),("金融","金融")]
CASE_BY_KEYWORD={c["keyword"]:c for c in CASE_LIST}
PENDING_SEARCH_USERS=set()
RECENT_VIEWS={}
RECENT_VIEWS_LIMIT=8


def case_person_name(case_item):
    alt = str(case_item.get("alt", ""))
    return alt.split("｜", 1)[0].strip() or case_item.get("keyword", "")


def send_analytics(case_item, event_type, page_no=None, button_position=None, button_label=None):
    payload = {
        "case_id": case_item["case"],
        "person_name": case_person_name(case_item),
        "event_type": event_type,
        "page_no": page_no,
        "button_position": button_position,
        "button_label": button_label,
    }
    try:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = Request(ANALYTICS_ENDPOINT, data=data, headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(req, timeout=2) as response:
            response.read(1)
    except Exception as exc:
        print("analytics warning:", exc)


def node_text(node):
    texts = []
    if isinstance(node, dict):
        if node.get("type") == "text" and node.get("text"):
            texts.append(str(node["text"]))
        for value in node.values():
            if isinstance(value, (dict, list)):
                texts.extend(node_text(value))
    elif isinstance(node, list):
        for item in node:
            texts.extend(node_text(item))
    return texts


def add_tracking_to_flex(flex_data, case_item):
    if not isinstance(flex_data, dict):
        return flex_data
    pages = flex_data.get("contents") if flex_data.get("type") == "carousel" else [flex_data]
    if not isinstance(pages, list):
        pages = [flex_data]

    for page_index, page in enumerate(pages, start=1):
        button_index = 0

        def walk(node):
            nonlocal button_index
            if isinstance(node, dict):
                action = node.get("action")
                if isinstance(action, dict) and action.get("type") == "uri" and action.get("uri"):
                    button_index += 1
                    labels = [t.strip() for t in node_text(node) if t.strip()]
                    label = labels[-1] if labels else f"按鈕{button_index}"
                    target = str(action["uri"])
                    is_share_button = "分享" in label and "名片" in label
                    is_direct_phone = target.lower().startswith("tel:")
                    if not is_share_button and not is_direct_phone and "/track/click" not in target:
                        wrapped = (
                            f"{TRACKING_BASE_URL}/track/click?case_id={quote(case_item['case'], safe='')}"
                            f"&page={page_index}&button={button_index}&label={quote(label, safe='')}"
                            f"&target={quote(target, safe='')}"
                        )
                        action["uri"] = wrapped
                for value in node.values():
                    if isinstance(value, (dict, list)):
                        walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(page)
    return flex_data


def inject_liff_tracking(content, case_item):
    marker = "const flexContent = "
    start = content.find(marker)
    if start >= 0:
        json_start = start + len(marker)
        try:
            decoder = json.JSONDecoder()
            flex_data, used = decoder.raw_decode(content[json_start:])
            flex_data = add_tracking_to_flex(flex_data, case_item)
            replacement = json.dumps(flex_data, ensure_ascii=False, separators=(",", ":"))
            content = content[:json_start] + replacement + content[json_start + used:]
        except Exception as exc:
            print("liff tracking parse warning:", exc)

    success_marker = "if (res) {"
    if success_marker in content and "card-analytics-share-success" not in content:
        share_js = (
            "if (res) {\n"
            "        // card-analytics-share-success\n"
            f"        fetch('{ANALYTICS_ENDPOINT}', {{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{case_id:{json.dumps(case_item['case'], ensure_ascii=False)},person_name:{json.dumps(case_person_name(case_item), ensure_ascii=False)},event_type:'share'}}),keepalive:true}}).catch(()=>{{}});"
        )
        content = content.replace(success_marker, share_js, 1)
    return content


def record_view(user_id,case_item):
    items=RECENT_VIEWS.setdefault(user_id,[]); kw=case_item["keyword"]
    if kw in items: items.remove(kw)
    items.insert(0,kw); del items[RECENT_VIEWS_LIMIT:]


def load_flex(filepath, case_item=None):
    base_dir=os.path.dirname(os.path.abspath(__file__)); full_path=os.path.join(base_dir,"templates",filepath)
    if not os.path.exists(full_path): return None
    with open(full_path,"r",encoding="utf-8") as f: content=f.read()
    today=date.today().strftime("%Y%m%d"); content=content.replace("?raw=true",f"?raw=true&v={today}")
    flex_data = json.loads(content)
    return add_tracking_to_flex(flex_data, case_item) if case_item else flex_data


def load_liff(filepath):
    base_dir=os.path.dirname(os.path.abspath(__file__)); full_path=os.path.join(base_dir,"templates",filepath)
    with open(full_path,"r",encoding="utf-8") as f: content=f.read()
    today=date.today().strftime("%Y%m%d"); content=content.replace("?raw=true",f"?raw=true&v={today}")
    case_key = filepath.split("/", 1)[0]
    case_item = next((c for c in CASE_LIST if c["case"] == case_key), None)
    return inject_liff_tracking(content, case_item) if case_item else content


def build_card_message(case_item):
    filepath=f"{case_item['case']}/card_{case_item['case'].split('_',1)[1]}.json"; flex_data=load_flex(filepath, case_item)
    if flex_data:
        send_analytics(case_item, "card_view")
        return FlexMessage(alt_text=case_item["alt"],contents=FlexContainer.from_dict(flex_data))
    return TextMessage(text="抱歉，名片檔案讀取失敗")


def search_cases(query):
    query=query.strip(); matched=[]
    if not query:return []
    for c in CASE_LIST:
        all_keywords=c["name_keywords"]+c["industry_keywords"]
        if any((query in kw) or (kw in query) for kw in all_keywords):matched.append(c)
    return matched


def normalize_name(text): return "".join(text.split()).lower()
def fuzzy_search_cases(query,threshold=0.5,limit=3):
    q=normalize_name(query)
    if not q:return []
    scored=[]
    for c in CASE_LIST:
        kws=[c["keyword"]]+c["name_keywords"]
        best=max([SequenceMatcher(None,q,normalize_name(k)).ratio() for k in kws if normalize_name(k)] or [0])
        if best>=threshold:scored.append((best,c))
    scored.sort(key=lambda x:(-x[0],x[1]["num"])); return [c for _,c in scored[:limit]]


def get_demo_cases(): return [CASE_BY_KEYWORD[k] for k in DEMO_KEYWORDS if k in CASE_BY_KEYWORD]
def build_list_flex(alt_text,header_text,matched_cases):
    rows=[]
    for c in matched_cases:
        rows.append({"type":"box","layout":"horizontal","spacing":"md","action":{"type":"message","label":c["alt"][:20],"text":c["keyword"]},"contents":[{"type":"box","layout":"vertical","width":"36px","height":"36px","cornerRadius":"18px","backgroundColor":"#473C38","justifyContent":"center","alignItems":"center","contents":[{"type":"text","text":str(c["num"]),"color":"#F8EED2","size":"sm","weight":"bold","align":"center"}]},{"type":"box","layout":"vertical","flex":1,"contents":[{"type":"text","text":c["alt"],"size":"sm","weight":"bold","color":"#473C38","wrap":True},{"type":"text","text":"・".join(c["industry_keywords"][:3]),"size":"xs","color":"#888888","wrap":True}]}]}); rows.append({"type":"separator","margin":"md"})
    if rows:rows.pop()
    bubble={"type":"bubble","size":"mega","body":{"type":"box","layout":"vertical","backgroundColor":"#FFFFFF","paddingAll":"16px","spacing":"md","contents":[{"type":"text","text":header_text,"size":"xs","color":"#888888"},{"type":"box","layout":"vertical","spacing":"md","contents":rows}]}}
    return FlexMessage(alt_text=alt_text,contents=FlexContainer.from_dict(bubble))
def build_search_result_flex(query,matched_cases):return build_list_flex(f"{query} 搜尋結果",f"「{query}」搜尋結果，共 {len(matched_cases)} 筆",matched_cases)
def build_suggestion_flex(query,suggested_cases):return build_list_flex("你可能想找的電子名片",f"找不到「{query}」，你是不是想找：",suggested_cases)
def build_demo_flex():
    d=get_demo_cases(); return build_list_flex("案例展示清單",f"案例展示清單，共 {len(d)} 筆",d)
def get_recently_added_cases():return sorted(CASE_LIST,key=lambda c:c["num"],reverse=True)[:RECENTLY_ADDED_COUNT]
def build_recent_flex(user_id):
    kws=RECENT_VIEWS.get(user_id,[]); cases=[CASE_BY_KEYWORD[k] for k in kws if k in CASE_BY_KEYWORD]
    for c in get_recently_added_cases():
        if c not in cases:cases.append(c)
    cases=cases[:RECENT_VIEWS_LIMIT]; return build_list_flex("最近查看的名片",f"最近查看的名片，共 {len(cases)} 筆",cases)


@app.route("/track/click")
def track_click():
    case_id = request.args.get("case_id", "")
    case_item = next((c for c in CASE_LIST if c["case"] == case_id), None)
    target = unquote(request.args.get("target", ""))
    if not case_item or not target:
        abort(400)
    try:
        page_no = int(request.args.get("page", ""))
    except ValueError:
        page_no = None
    button_no = request.args.get("button", "")
    label = unquote(request.args.get("label", ""))[:120]
    send_analytics(case_item, "button_click", page_no, f"button{button_no}" if button_no else None, label)
    return redirect(target, code=302)


# Short URLs are generated here; card image optimization is handled by the GitHub Actions workflow.
def card_short_code(case_id):
    return hashlib.sha256(f"mr-card:{case_id}".encode("utf-8")).hexdigest()[:10]


def render_card_preview(case_item, canonical_url):
    case_id = case_item["case"]
    person_name = case_person_name(case_item)
    target_url = (
        "https://mrbusinesslab.github.io/MR_card/mr-shared-card-page/"
        f"?case={quote(case_id, safe='')}"
    )
    title = f"{person_name}的電子名片｜MR BUSINESS LAB"
    description = f"{person_name}的專屬電子名片｜MR BUSINESS LAB"
    page = f"""<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{escape(canonical_url)}">
  <meta name="robots" content="noindex">
  <script>window.location.replace({json.dumps(target_url)});</script>
</head>
<body>
  <p><a href="{escape(target_url)}">開啟{escape(person_name)}的電子名片</a></p>
</body>
</html>"""
    return page, 200, {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "public, max-age=300",
    }


def render_mn13_preview(canonical_url):
    target_url = (
        "https://mrbusinesslab.github.io/MR_card/mr-shared-card-page/"
        "?case=case1_%E5%B0%8F%E5%A6%82%E5%A6%82&variant=mn13"
    )
    title = "小如如｜MN13 Beauty 電子名片"
    description = "小如如的 MN13 Beauty 專屬美容美體電子名片"
    page = f"""<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{escape(canonical_url)}">
  <meta name="robots" content="noindex">
  <script>window.location.replace({json.dumps(target_url)});</script>
</head>
<body>
  <p><a href="{escape(target_url)}">開啟小如如的 MN13 Beauty 電子名片</a></p>
</body>
</html>"""
    return page, 200, {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "public, max-age=300",
    }


@app.route("/card/<short_code>")
def card_preview(short_code):
    case_item = next(
        (item for item in CASE_LIST if card_short_code(item["case"]) == short_code.lower()),
        None,
    )
    if not case_item:
        abort(404)
    canonical_url = f"{TRACKING_BASE_URL}/card/{short_code.lower()}"
    return render_card_preview(case_item, canonical_url)


@app.route("/card/ruru")
def card_preview_ruru():
    case_item = next(c for c in CASE_LIST if c["case"] == "case1_小如如")
    return render_card_preview(case_item, f"{TRACKING_BASE_URL}/card/ruru")


@app.route("/card/<short_code>/mn13")
def card_preview_mn13(short_code):
    ruru_code = card_short_code("case1_小如如")
    if short_code.lower() != ruru_code:
        abort(404)
    canonical_url = f"{TRACKING_BASE_URL}/card/{ruru_code}/mn13"
    return render_mn13_preview(canonical_url)


@app.route("/card/mn13")
def card_preview_mn13_alias():
    return render_mn13_preview(f"{TRACKING_BASE_URL}/card/mn13")


@app.route("/cases")
def cases(): return "MR Bot",200
@app.route("/callback",methods=["POST"])
def callback():
    signature=request.headers.get('X-Line-Signature'); body=request.get_data(as_text=True)
    try:handler.handle(body,signature)
    except InvalidSignatureError:abort(400)
    return 'OK'

@app.route("/liff/<case_num>/card_<name>.json")
def liff_card_json(case_num, name):
    case_key = f"{case_num}_{name}"
    case_item = next((c for c in CASE_LIST if c["case"] == case_key), None)
    if not case_item:
        abort(404)
    filepath = f"{case_key}/card_{name}.json"
    flex_data = load_flex(filepath, case_item)
    if not flex_data:
        abort(404)
    return app.response_class(
        json.dumps(flex_data, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )


@app.route("/liff/case1/小如如")
def liff_小如如():return load_liff("case1_小如如/liff_小如如.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case1/mn13")
def liff_小如如_mn13():return load_liff("case1_小如如/liff_小如如_mn13.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case1/card_小如如_mn13.json")
def liff_card_小如如_mn13():
    case_item = next(c for c in CASE_LIST if c["case"] == "case1_小如如")
    flex_data = load_flex("case1_小如如/card_小如如_mn13.json", case_item)
    if not flex_data:
        abort(404)
    return app.response_class(json.dumps(flex_data, ensure_ascii=False), content_type="application/json; charset=utf-8")
@app.route("/liff/case2/鍾師富")
def liff_鍾師富():return load_liff("case2_鍾師富/liff_鍾師富.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case3/emma")
def liff_emma():return load_liff("case3_emma/liff_emma.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case4/傑哥")
def liff_傑哥():return load_liff("case4_傑哥/liff_傑哥.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case5/一昌")
def liff_一昌():return load_liff("case5_一昌/liff_一昌.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case6/寧寧")
def liff_寧寧():return load_liff("case6_寧寧/liff_寧寧.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case7/雙雙")
def liff_雙雙():return load_liff("case7_雙雙/liff_雙雙.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case8/林威")
def liff_林威():return load_liff("case8_林威/liff_林威.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case9/昺諺")
def liff_昺諺():return load_liff("case9_昺諺/liff_昺諺.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case10/竹勝")
def liff_竹勝():return load_liff("case10_竹勝/liff_竹勝.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case11/耀宗")
def liff_耀宗():return load_liff("case11_耀宗/liff_耀宗.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case12/凱程")
def liff_凱程():return load_liff("case12_凱程/liff_凱程.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case13/致為")
def liff_致為():return load_liff("case13_致為/liff_致為.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case14/一晉")
def liff_一晉():return load_liff("case14_一晉/liff_一晉.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case16/齊齊")
def liff_齊齊():return load_liff("case16_齊齊/liff_齊齊.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case17/重凱")
def liff_重凱():return load_liff("case17_重凱/liff_重凱.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case18/煒達")
def liff_煒達():return load_liff("case18_煒達/liff_煒達.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case20/灃益")
def liff_灃益():return load_liff("case20_灃益/liff_灃益.html"),200,{"Content-Type":"text/html; charset=utf-8"}
@app.route("/liff/case21/信綜")
def liff_信綜():return load_liff("case21_信綜/liff_信綜.html"),200,{"Content-Type":"text/html; charset=utf-8"}


@app.route("/liff/case22/美儀")
def liff_美儀():
    return load_liff("case22_美儀/liff_美儀.html"), 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/liff/case25/奕訢")
def liff_奕訢():
    return load_liff("case25_奕訢/liff_奕訢.html"), 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/liff/case26/coco")
def liff_coco():
    return load_liff("case26_coco/liff_coco.html"), 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/liff/case27/duke")
def liff_duke():
    return load_liff("case27_duke/liff_duke.html"), 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/liff/case28/念誠")
def liff_念誠():
    return load_liff("case28_念誠/liff_念誠.html"), 200, {"Content-Type": "text/html; charset=utf-8"}

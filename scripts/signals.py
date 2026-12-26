"""분야마다 짝(많이 본 기사 ↔ 같은 언론사·가까운 날의 나머지 기사)을 만들고 본문·사진·댓글·반응·독자 나이/성별을 붙인다.

짝을 같은 언론사로 묶는 까닭: 큰 언론사 기사는 무엇이든 많이 읽혀서, 섞어 비교하면 언론사 크기를 제목의 힘으로 착각한다.
"""
import collections, hashlib, html, json, random, re, sys
from concurrent.futures import ThreadPoolExecutor
from collect import WORK, clean, get

BORING = re.compile(r"인사\]|\[인사|부고|\[?포토|운세|만평|사설|\[표\]|그래픽|게시판|동정|\[알림|칼럼|기고|날씨\]|^\[속보\]\s*$|스포츠중계|오늘의 경기")
HEALTH = re.compile(r"의사|건강|암\b|[가-힣]암 |혈당|혈압|당뇨|콜레스테롤|치매|감염|바이러스|증상|수면|영양|비타민|공복|염증|비만|다이어트|근육|질환|환자|약사")
random.seed(12)


SPORT_PATH = {"kbo": "kbaseball", "mlb": "wbaseball", "kleague": "kfootball", "epl": "wfootball", "worldfootballetc": "wfootball", "footballetc": "kfootball", "kbl": "basketball", "wkbl": "basketball", "nba": "basketball", "sportsetc": "general"}


def art(r, get=get):
    host = {"연예": f"https://m.entertain.naver.com/article/{r['oid']}/{r['aid']}", "스포츠": f"https://m.sports.naver.com/{SPORT_PATH.get(r.get('kind'), r.get('kind')) or 'general'}/article/{r['oid']}/{r['aid']}"}
    q = get(host.get(r["sec"], f"https://n.news.naver.com/mnews/article/{r['oid']}/{r['aid']}")); t = q.text if q else ""
    b = re.search(r'id="dic_area".*?>(.*?)</article>', t, re.S) or re.search(r'id="(?:dic_area|comp_news_article|newsct_article)".*?>(.*)', t, re.S) or re.search(r'class="_article_content[^>]*>(.*)', t, re.S); raw = b[1] if b else ""
    raw = re.sub(r'<em class="img_desc">.*?</em>|<script.*?</script>|<style.*?</style>', " ", raw, flags=re.S)
    r["body"] = clean(raw)[:5000]; r["nimg"] = len(re.findall(r"<img", raw)); r["pick"] = "media_end_head_channel_pick" in t
    m = re.search(r'og:image" content="([^"]+)', t); u = html.unescape(m[1]) if m else r.get("img") or ""
    if u and "ogtag" not in u:
        p = WORK / "img" / (hashlib.md5(u.encode()).hexdigest() + ".jpg")
        if not p.exists() and (i := get(re.sub(r"\?.*$", "?type=w647", u))): p.write_bytes(i.content)
        if p.exists(): r["im"] = p.name
    k = {"연예": "entertain", "스포츠": "sports"}.get(r["sec"], "news")
    c = get(f"https://apis.naver.com/commentBox/cbox/web_naver_list_json.json?ticket=news&templateId=default_society&pool=cbox5&lang=ko&country=KR&objectId=news{r['oid']}%2C{r['aid']}&pageSize=10&indexSize=10&page=1&sort=FAVORITE&initialize=true", f"https://n.news.naver.com/mnews/article/comment/{r['oid']}/{r['aid']}")
    try: x = c.json()["result"]
    except Exception: x = {}
    r["ncom"] = (x.get("count") or {}).get("comment"); g = x.get("graph") or {}
    if g.get("gender") and not g.get("empty") and (r["ncom"] or 0) >= 100: r["who"] = dict(male=g["gender"]["male"], old={o["age"]: o["value"] for o in g["old"]})
    r["com"] = [dict(t=clean(z["contents"])[:160], up=z["sympathyCount"], down=z["antipathyCount"]) for z in x.get("commentList") or [] if z.get("contents")][:6]  # 작성자 정보는 받지 않는다
    svc = {"news": ("news", "NEWS", "ne"), "entertain": ("news", "ENTERTAIN", "ne"), "sports": ("sports", "SPORTS", "ne")}[k]
    l = get(f"https://{svc[0]}.like.naver.com/v1/search/contents?suppress_response_codes=true&q={svc[1]}%5B{svc[2]}_{r['oid']}_{r['aid']}%5D&isDuplication=false", "https://n.news.naver.com/")
    try: r["react"] = {z["reactionTypeCode"]["description"] if z.get("reactionTypeCode") else z["reactionType"]: z["count"] for z in l.json()["contents"][0]["reactions"]}
    except Exception: r["react"] = {}
    return r


def main():
    PER = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    (WORK / "img").mkdir(exist_ok=True); R = [r for w in ("top", "rest", "ent", "sports") for r in json.loads((WORK / f"{w}.json").read_text()) if r.get("aid") and not BORING.search(r["title"])]
    for r in R:
        if r["sec"] == "생활/문화" and HEALTH.search(r["title"]): r["sec"] = "건강"
    T = collections.defaultdict(list); C = collections.defaultdict(dict); ranked = {(r["oid"], r["aid"]) for r in R if r["src"] == "top"}
    for r in R:
        if r["src"] == "top": T[r["sec"]].append(r)
        elif (r["oid"], r["aid"]) not in ranked: C[(r["sec"], r["oid"])].setdefault(r["aid"], r)
    out = []
    for s, x in T.items():
        lim = 8 if s in ("연예", "스포츠", "건강") else 1; x = [r for r in x if (r["rank"] or 99) <= lim and r["views"] and C.get((s, r["oid"]))]; random.shuffle(x); x.sort(key=lambda r: -r["views"]); x = x[:PER * 3]; random.shuffle(x)
        seen, per, n = set(), collections.Counter(), 0
        for r in x:
            key = r["title"][:9]; cap = 12 if s == "건강" else 5 if s in ("연예", "스포츠") else 2
            if key in seen or per[r["oid"]] >= cap or n >= PER: continue
            pool = [c for c in C[(s, r["oid"])].values() if c["aid"] not in seen]; near = [c for c in pool if c["day"] == r["day"]] or pool
            if not near: continue
            c = random.choice(near); seen |= {key, c["aid"]}; per[r["oid"]] += 1; pid = f"{s}-{n:02d}"; n += 1; out += [dict(r, grp="top", pid=pid), dict(c, grp="rest", pid=pid)]
    with ThreadPoolExecutor(8) as ex: out = list(ex.map(art, out))
    (WORK / "pairs.json").write_text(json.dumps(out, ensure_ascii=False))
    for s in T:
        for g in ("top", "rest"):
            y = [r for r in out if r["sec"] == s and r["grp"] == g]; ok = lambda f: sum(bool(f(r)) for r in y); print(f"{s:<6}{g:<5}{len(y):>3} 본문 {ok(lambda r: len(r['body'])>150)} 사진 {ok(lambda r: r.get('im'))} PICK {ok(lambda r: r['pick'])} 댓글수 {ok(lambda r: r['ncom'] is not None)} 독자표 {ok(lambda r: r.get('who'))} 반응 {ok(lambda r: sum(r['react'].values()))}")


if __name__ == "__main__":
    main()

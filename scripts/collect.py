"""네이버 랭킹뉴스와 구글 뉴스를 분야별로 모은다. 결과는 work/ 에만 두고 저장소에는 올리지 않는다.

python3 scripts/collect.py top|rest|ent|sports|google [--days 6] [--end 20261225]
  top     언론사별·분야별 많이 본 기사(조회수 포함)      rest   같은 날 같은 분야의 나머지 기사(비교군)
  ent     연예 많이 본 30 + 나머지                        sports 스포츠 많이 본 20 + 종목별 나머지
  google  구글 뉴스 주제 9개의 지금 화면
"""
import argparse, datetime as dt, html, json, os, random, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import httpx

WORK = Path(os.environ.get("CLICK_WORK") or Path(__file__).resolve().parents[1] / "work")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
SECT = {"100": "정치", "101": "경제", "102": "사회", "103": "생활/문화", "104": "세계", "105": "IT/과학"}
HEALTH_PRESS = ("296", "346")  # 코메디닷컴, 헬스조선: 건강 전문이라 언론사 전체 순위를 쓴다
KINDS = ("kbaseball", "wbaseball", "kfootball", "wfootball", "basketball", "volleyball", "golf", "general")
GOOGLE = ("TOP", "NATION", "WORLD", "BUSINESS", "TECHNOLOGY", "SCIENCE", "ENTERTAINMENT", "SPORTS", "HEALTH")
cli = httpx.Client(timeout=15, headers={"User-Agent": UA}, follow_redirects=True, limits=httpx.Limits(max_connections=8))
clean = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def get(url, ref=None):
    for n in range(3):
        try:
            r = cli.get(url, headers={"Referer": ref} if ref else None)
            if r.status_code == 200:
                return r
        except httpx.HTTPError:
            pass
        time.sleep(.6 * (n + 1))
    return None


def presses():
    t = "".join(r.text for u in ("https://m.news.naver.com/rankingList", "https://news.naver.com/main/ranking/popularDay.naver") if (r := get(u)))
    return sorted(set(re.findall(r"media\.naver\.com/press/(\d{3})/ranking", t)) | set(re.findall(r"n\.news\.naver\.com/article/(\d{3})/", t)))


def top(oid, day, kind="section"):
    r = get(f"https://media.naver.com/press/{oid}/ranking?type={kind}&date={day}"); t = r.text if r else ""; out = []
    m = re.search(r"<title[^>]*>\s*([^:<]+?)\s*::", t); press = m[1].strip() if m else oid
    for b in (re.split(r'<strong class="press_ranking_head_title">', t)[1:] if kind == "section" else [t]):
        sec = clean(b.split("<", 1)[0]) if kind == "section" else "건강"
        if kind == "section" and sec not in SECT.values():
            continue
        for n, (u, ti, rest) in enumerate(re.findall(r'<a href="([^"]+/article/[^"]+)"[^>]*>.*?list_title">(.*?)</strong>(.*?)</a>', b, re.S), 1):
            a = re.search(r"/article/\d+/(\d+)", u); v = re.search(r"조회수\s*([\d,]+)", clean(rest)); im = re.search(r'<img src="([^"?]+)', rest)
            if a and "{{" not in ti:
                out.append(dict(src="top", sec=sec, oid=oid, press=press, day=day, rank=n, aid=a[1], title=clean(ti), views=int(v[1].replace(",", "")) if v else None, img=im[1] if im else ""))
    return out


def rest(sid, day, page):
    r = get(f"https://news.naver.com/main/list.naver?mode=LSD&mid=sec&sid1={sid}&date={day}&page={page}"); t = r.content.decode("euc-kr", "replace") if r else ""; out = {}
    for o, a, ti in re.findall(r'href="https://n\.news\.naver\.com/mnews/article/(\d{3})/(\d+)[^"]*"[^>]*>\s*([^<]{8,}?)\s*</a>', t):
        out[(o, a)] = dict(src="rest", sec=SECT[sid], oid=o, day=day, aid=a, title=clean(ti))
    return list(out.values())


def health_rest(oid, day, page):
    r = get(f"https://news.naver.com/main/list.naver?mode=LPOD&mid=sec&oid={oid}&listType=title&date={day}&page={page}"); t = r.content.decode("euc-kr", "replace") if r else ""
    return [dict(src="rest", sec="건강", oid=oid, day=day, aid=a, title=clean(ti)) for a, ti in re.findall(rf'href="https://n\.news\.naver\.com/mnews/article/{oid}/(\d+)[^"]*"[^>]*>([^<]{{8,}})</a>', t)]


def api(host, path, sec, src, day):
    r = get(f"https://api-gw.{host}.naver.com/{path}", f"https://m.{host}.naver.com/")
    try: x = (r.json().get("result") or {}) if r else {}
    except ValueError: x = {}
    return [dict(src=src, sec=sec, oid=a.get("officeId") or a.get("oid"), aid=a.get("articleId") or a.get("aid"), day=day, rank=a.get("rank"), press=a.get("officeName") or a.get("sourceName"), kind=a.get("sectionId") or "",
                 title=clean(a["title"]), views=a.get("hitCount") or a.get("count"), img=(a.get("thumbnail") or "").split("?")[0]) for a in x.get("articles") or x.get("newsList") or []]


def google(topic):
    p = "" if topic == "TOP" else f"/headlines/section/topic/{topic}"; r = get(f"https://news.google.com/rss{p}?hl=ko&gl=KR&ceid=KR:ko"); out = []
    for n, x in enumerate(re.findall(r"<item>(.*?)</item>", r.text if r else "", re.S), 1):
        g = lambda k: clean(html.unescape((re.search(rf"<{k}[^>]*>(.*?)</{k}>", x, re.S) or [0, ""])[1]))
        t, s = g("title"), g("source"); d = html.unescape((re.search(r"<description>(.*?)</description>", x, re.S) or [0, ""])[1])
        out.append(dict(src="google", topic=topic, rank=n, title=t.removesuffix(f" - {s}"), press=s, at=g("pubDate"), others=[clean(q) for q in re.findall(r"<li>.*?<a[^>]*>(.*?)</a>", d, re.S)][1:]))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["top", "rest", "ent", "sports", "google"]); ap.add_argument("--days", type=int, default=6)
    ap.add_argument("--end", default=(dt.date.today() - dt.timedelta(days=1)).strftime("%Y%m%d")); ap.add_argument("--pages", type=int, default=14); a = ap.parse_args()
    end = dt.datetime.strptime(a.end, "%Y%m%d").date(); days = [(end - dt.timedelta(days=i)).strftime("%Y%m%d") for i in range(a.days)]; random.seed(7); J = []
    if a.what == "top": J = [(top, o, d) for o in presses() for d in days] + [(top, o, d, "popular") for o in HEALTH_PRESS for d in days]
    if a.what == "rest": J = [(rest, s, d, p) for s in SECT for d in days for p in random.sample(range(1, 50), a.pages)] + [(health_rest, o, d, p) for o in HEALTH_PRESS for d in days for p in (1, 2, 3)]
    if a.what == "ent": J = [(api, "entertain", f"ranking/most-viewed?date={d}&pageSize=30", "연예", "top", d) for d in days] + [(api, "entertain", f"news/articles?date={d}&page={p}&pageSize=50", "연예", "rest", d) for d in days for p in random.sample(range(1, 16), 5)]
    if a.what == "sports": J = [(api, "sports", f"news/rankings/popular?date={d}", "스포츠", "top", d) for d in days] + [(api, "sports", f"news/articles/{k}?sort=latest&date={d}&page={p}&pageSize=40&isPhoto=N", "스포츠", "rest", d) for d in days for k in KINDS for p in (1, 3)]
    if a.what == "google": J = [(google, t) for t in GOOGLE]
    random.shuffle(J); WORK.mkdir(parents=True, exist_ok=True); R = []; t0 = time.time(); F = WORK / f"{a.what}.json"
    with ThreadPoolExecutor(6) as ex:
        for n, f in enumerate(as_completed([ex.submit(j[0], *j[1:]) for j in J]), 1):
            R += f.result()
            if n % 60 == 0 or n == len(J):
                F.write_text(json.dumps(R, ensure_ascii=False)); print(a.what, f"{n}/{len(J)}", len(R), f"{time.time()-t0:.0f}초", flush=True)
    print("DONE", a.what, len(R), flush=True)


if __name__ == "__main__":
    main()

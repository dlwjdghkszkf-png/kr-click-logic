"""커뮤니티 게시판 목록에서 제목과 조회수를 모은다. 본문·글쓴이는 받지 않는다.

같은 게시판, 앞뒤 이웃 글(오래된 만큼 조회가 쌓이므로)의 중앙값으로 나눈 배수(rel)를 붙인다. 원문 제목은 저장소에 올리지 않는다(work/).
python3 scripts/boards.py out.json [--pages 12]
"""
import argparse, json, re, statistics as st, time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

B = {  # 이름: (주소, 시작 쪽, 쪽 간격)
    "theqoo": ("https://theqoo.net/hot?page={}", 2, 1), "dcbest": ("https://gall.dcinside.com/board/lists/?id=dcbest&page={}", 3, 2),
    "dccat": ("https://gall.dcinside.com/board/lists/?id=cat&page={}&exception_mode=recommend", 2, 1),
    "ppomppu": ("https://www.ppomppu.co.kr/hot.php?category=2&page={}", 2, 1), "ruliweb": ("https://bbs.ruliweb.com/best/humor_only?page={}", 3, 1),
    "instiz": ("https://www.instiz.net/pt?srt=3&page={}", 1, 1), "pann": ("https://pann.nate.com/talk/ranking/d?page={}", 1, 1),
    "bobae": ("https://www.bobaedream.co.kr/list?code=best&page={}", 2, 1), "clien": ("https://www.clien.net/service/board/park?&od=T33&po={}", 1, 1),
    "mlbpark": ("https://mlbpark.donga.com/mp/b.php?p={}&m=list&b=bullpen&select=&query=", 901, 300), "inven": ("https://www.inven.co.kr/board/webzine/2097?p={}", 4, 2),
    "todayhumor": ("https://www.todayhumor.co.kr/board/list.php?table=bestofbest&page={}", 2, 1), "82cook": ("https://www.82cook.com/entiz/enti.php?bn=15&page={}", 20, 8),
    "humoruniv": ("http://web.humoruniv.com/board/humor/list.html?table=pds&pg={}", 1, 1), "etoland": ("https://www.etoland.co.kr/bbs/board.php?bo_table=etohumor07&page={}", 3, 2),
    "arca": ("https://arca.live/b/live?p={}", 2, 1), "slr": ("https://www.slrclub.com/bbs/zboard.php?id=hot_article&page={}", 2, 1)}
H = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36", "Accept-Language": "ko-KR,ko;q=0.9"}
WHEN = re.compile(r"\d{2,4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}:\d{2}(:\d{2})?|(?<!\d)\d{1,2}[.-]\d{2}(?!\d)|\([\d.]+\)|\d+\s*(일|시간|분)( 전)?")

NOTICE = re.compile(r"공지|필독|이용\s*(규칙|안내)|이벤트 안내|운영자|신고 안내")


def rows(html, url):
    from bs4 import BeautifulSoup
    out, seen = [], set()
    for x in BeautifulSoup(html, "html.parser").select("tr, li, a.vrow, div.list_item, a[href*='read.html']"):
        if x.name != "a" and x.select_one("tr, li, div.list_item"): continue
        links = [x] if x.name == "a" else x.find_all("a", href=True)
        names = [(re.sub(r"\s+", " ", (a.select_one(".title") or a).get_text(" ", strip=True)), a.get("href", "")) for a in links]
        names = [(t, h) for t, h in names if len(re.findall(r"[가-힣]", t)) >= 4]
        if not names: continue
        t, h = max(names, key=lambda v: len(v[0])); full = re.sub(r"\s+", " ", x.get_text(" ", strip=True))
        ids = set(re.findall(r"\d{4,}", h)); cut = full.split(t, 1)[-1]
        nums = [n for part in (cut, full) for n in [[int(v.replace(",", "")) for v in re.findall(r"(?<![\w.])\d[\d,]*(?![\w.])", WHEN.sub(" ", part)) if len(v.replace(",", "")) < 8 and v.replace(",", "") not in ids]] if n][:1]
        nums = nums[0] if nums else []; seenv = re.search(r"조회(?:수)?\s*:?\s*([\d,]+)", full)
        if seenv: nums = [int(seenv[1].replace(",", ""))]
        if NOTICE.search(t) or NOTICE.search(full[:12]): continue
        t = re.split(r"\s+(?:l\s+)?조회\s*[\d,]+|\s+\d+\s+\d{1,2}[.:]\d{2}", t)[0]; t = re.sub(r"\s*[\[(]\s*\d+\s*[\])]\s*$|\s+\d+$", "", t).strip(); key = urljoin(url, h).split("&page")[0]
        if nums and 6 <= len(t) <= 90 and key not in seen: seen.add(key); out.append({"t": t, "v": max(nums)})
    return out


def board(k, pages):
    import requests
    u, a, step = B[k]; s, got, seen = requests.Session(), [], set()
    for i in range(pages):
        url = u.format(a + i * step)
        try: r = s.get(url, headers=H, timeout=12)
        except Exception: continue
        if r.status_code != 200: break
        if not r.encoding or r.encoding.lower() == "iso-8859-1": r.encoding = r.apparent_encoding
        page = [x for x in rows(r.text, url) if x["t"] not in seen]; seen |= {x["t"] for x in page}; got += page; time.sleep(1.0)
    for i, x in enumerate(got):
        near = [y["v"] for y in got[max(0, i - 12):i + 13] if y is not x]
        x.update(b=k, rel=round(x["v"] / max(1, st.median(near)), 3) if len(near) >= 8 else None)
    return got


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--pages", type=int, default=12); a = ap.parse_args()
    res = list(ThreadPoolExecutor(len(B)).map(lambda k: board(k, a.pages), B)); allr = [x for r in res for x in r]
    json.dump(allr, open(a.out, "w"), ensure_ascii=False)
    for k, r in zip(B, res):
        g = [x for x in r if x["rel"]]; print(f"{k:11}{len(r):5}  조회 중앙 {int(st.median([x['v'] for x in r])) if r else 0:7}  | " + " | ".join(f"{x['rel']}배 {x['t'][:26]}" for x in sorted(g, key=lambda x: -x["rel"])[:2]))
    print("합계", len(allr))

"""네이버 블로그 주제별 홈판 기록(homefeed.db)에서 **같은 블로그 안의** 반응 좋은 글 ↔ 낮은 글을 짝지어 대표 사진과 본문을 모은다.

뉴스 사진에는 글자를 못 얹으므로 "썸네일에 글자를 넣을까" 는 뉴스로 답할 수 없다. 그래서 블로그를 따로 잰다.
같은 블로그끼리 묶는 까닭: 이웃이 많은 블로그는 무엇을 올려도 공감이 많다. 공감·댓글은 클릭이 아니라 반응이라는 한계가 있다.
python3 scripts/blogs.py --db homefeed.db [--per 80]   → work/blogs.json, work/bimg/
"""
import argparse, collections, html, json, random, re, sqlite3, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import httpx
from collect import WORK, clean

DIRS = {12: "스타·연예인", 16: "반려동물", 33: "비즈니스·경제", 10: "방송", 18: "패션·미용", 15: "육아·결혼", 30: "IT·컴퓨터", 32: "건강·의학"}
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
cli = httpx.Client(timeout=15, headers={"User-Agent": UA}, follow_redirects=True); random.seed(7)
AD = re.compile(r"소정의|원고료|제공받아|협찬|체험단|파트너스|서포터즈")


def pick(db, per):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True); P = {r[0]: dict(zip(("no", "blog", "title", "seq", "at", "thumb"), r)) for r in con.execute("select logNo,blog,title,seq,addDate,thumb from posts where thumb<>''")}
    for ts, no, s, c in con.execute("select ts,logNo,sympathy,comment from obs where kind='feed'"):
        p = P.get(no)
        if not p or s is None: continue
        age = datetime.fromisoformat(ts).timestamp() - p["at"] / 1000
        if 16 * 3600 <= age <= 40 * 3600 and age > p.get("age", 0): p.update(age=age, like=s, com=c or 0)  # 올린 지 16~40시간 사이의 마지막 값
    B = collections.defaultdict(list)
    for p in P.values():
        if "like" in p: B[(p["seq"], p["blog"])].append(p)
    out = []
    for s in DIRS:
        x = []
        for (q, b), v in B.items():
            if q != s or len(v) < 3: continue
            v.sort(key=lambda p: p["like"]); lo, hi = v[0], v[-1]
            if hi["like"] >= 8 and hi["like"] >= 1.4 * max(lo["like"], 1): x.append((hi, lo))
        random.shuffle(x); print(DIRS[s], "가능한 짝", len(x))
        for n, (hi, lo) in enumerate(x[:per]): out += [dict(hi, sec=DIRS[s], grp="top", pid=f"{s}-{n:03d}"), dict(lo, sec=DIRS[s], grp="rest", pid=f"{s}-{n:03d}")]
    return out


def one(r):
    time.sleep(.35); q = cli.get(f"https://m.blog.naver.com/{r['blog']}/{r['no']}"); t = q.text
    m = re.search(r'class="se-main-container".*', t, re.S); t = m[0] if m else ""; seq, para = "", []
    for k, seg in re.findall(r'<div class="se-component se-([a-zA-Z]+)[^"]*"(.*?)(?=<div class="se-component se-|$)', t, re.S):
        c = {"text": "T", "image": "I", "imageStrip": "I", "imageGroup": "I", "sticker": "K", "quotation": "Q", "sectionTitle": "H", "oglink": "L", "video": "V", "table": "B"}.get(k, ""); seq += c
        if c in "TQH" and c: para += [("#" if c != "T" else "") + x for x in (clean(p).replace("\u200b", "").strip() for p in re.findall(r"<p[^>]*se-text-paragraph[^>]*>(.*?)</p>", seg, re.S)) if x]
    r["seq_"] = seq; r["lines"] = "\n".join(para)[:9000]; r["ad"] = bool(AD.search(r["lines"]))
    p = WORK / "bimg" / f"{r['no']}.jpg"
    if not p.exists():
        i = cli.get(re.sub(r"\?type=\w+", "?type=w800", html.unescape(r["thumb"])))
        if i.status_code != 200 or len(i.content) < 800: i = cli.get(html.unescape(r["thumb"]))
        if i.status_code == 200: p.write_bytes(i.content)
    if p.exists(): r["im"] = p.name
    return r


def main():
    a = argparse.ArgumentParser(); a.add_argument("--db", required=True); a.add_argument("--per", type=int, default=80); a = a.parse_args()
    (WORK / "bimg").mkdir(exist_ok=True); P = pick(a.db, a.per); out = []; f = WORK / "blogs.json"; print(len(P), flush=True)
    with ThreadPoolExecutor(3) as ex:
        for i, j in enumerate(as_completed([ex.submit(one, r) for r in P]), 1):
            try: out.append(j.result())
            except Exception as e: print("실패", type(e).__name__, str(e)[:80], flush=True)
            if i % 100 == 0: f.write_text(json.dumps(out, ensure_ascii=False)); print(i, "본문", sum(len(r["lines"]) > 200 for r in out), "사진", sum(bool(r.get("im")) for r in out), flush=True)
    f.write_text(json.dumps(out, ensure_ascii=False)); print("끝", len(out), "본문", sum(len(r["lines"]) > 200 for r in out), "사진", sum(bool(r.get("im")) for r in out))


if __name__ == "__main__":
    main()

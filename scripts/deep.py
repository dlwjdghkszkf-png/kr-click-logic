"""사진과 본문을 크게 다시 모은다. signals.py(분야당 24짝, 사람이 읽을 몫)와 달리 기계로 잴 몫이라 짝을 많이 만든다.

짝 = 같은 언론사·같은 날의 많이 본 기사 ↔ 순위 밖 기사. 본문은 문단 줄바꿈을 살려 둔다(첫 문단·답 위치를 재야 하므로).
python3 scripts/deep.py [분야당 짝 수=110]   → work/deep.json, work/img/
"""
import collections, json, random, re, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
from collect import UA, WORK, clean
from signals import BORING, HEALTH, art

random.seed(26)
BR = re.compile(r"<br\s*/?>|</p>|</div>|</h\d>|</li>", re.I)


cli = httpx.Client(timeout=httpx.Timeout(6, pool=60), headers={"User-Agent": UA}, follow_redirects=True, limits=httpx.Limits(max_connections=12))


def get(u, ref=None):
    for _ in range(2):
        try:
            q = cli.get(u, headers={"Referer": ref} if ref else None)
            if q.status_code == 200: return q
            if q.status_code == 404: return None
        except httpx.HTTPError: pass
    return None


def lines(raw):
    raw = re.sub(r'<em class="img_desc">.*?</em>|<script.*?</script>|<style.*?</style>|<!--.*?-->', " ", raw, flags=re.S)
    return "\n".join(x for x in (clean(p) for p in BR.sub("\n", raw).split("\n")) if x)[:8000]


def one(r):
    keep = {}
    def spy(u, ref=None, _g=get):
        q = _g(u, ref)
        if q is not None and "/article/" in u and "comment" not in u: keep["t"] = q.text
        return q
    r = art(dict(r), spy); t = keep.get("t", "")
    m = re.search(r'id="dic_area".*?>(.*?)</article>', t, re.S) or re.search(r'class="_article_content[^>]*>(.*?)</article>', t, re.S) or re.search(r'class="_article_content[^>]*>(.*)', t, re.S)
    r["lines"] = lines(m[1]) if m else ""; r["cap"] = [clean(c) for c in re.findall(r'<em class="img_desc">(.*?)</em>', t, re.S)][:5]
    return r


def pairs(per):
    R = [r for w in ("top", "rest", "ent", "sports") for r in json.loads((WORK / f"{w}.json").read_text()) if r.get("aid") and not BORING.search(r["title"])]
    for r in R:
        if r["sec"] == "생활/문화" and HEALTH.search(r["title"]): r["sec"] = "건강"
    T, C = collections.defaultdict(list), collections.defaultdict(list); ranked = {(r["oid"], r["aid"]) for r in R if r["src"] == "top"}
    for r in R:
        if r["src"] == "top": T[r["sec"]].append(r)
        elif (r["oid"], r["aid"]) not in ranked: C[(r["sec"], r["oid"], r["day"])].append(r)
    out = []
    for s, x in T.items():
        lim = 10 if s in ("연예", "스포츠", "건강") else 2; x = [r for r in x if (r["rank"] or 99) <= lim]; random.shuffle(x); seen, n, press = set(), 0, collections.Counter()
        cap = max(4, per // 12) if s not in ("연예", "스포츠", "건강") else per // 3
        for r in x:
            pool = [c for c in C[(s, r["oid"], r["day"])] if c["aid"] not in seen]
            if r["title"][:9] in seen or press[r["oid"]] >= cap or not pool or n >= per: continue
            c = random.choice(pool); seen |= {r["title"][:9], c["aid"]}; press[r["oid"]] += 1; pid = f"{s}-{n:03d}"; n += 1; out += [dict(r, grp="top", pid=pid), dict(c, grp="rest", pid=pid)]
    return out


def main():
    P = pairs(int(sys.argv[1]) if len(sys.argv) > 1 else 110); print(len(P), collections.Counter(r["sec"] for r in P), flush=True); f = WORK / "deep.json"; key = lambda r: (r["pid"], r["grp"], r["aid"])
    out = [r for r in (json.loads(f.read_text()) if f.exists() else []) if key(r) in {key(x) for x in P}]; have = {key(r) for r in out}; P = [r for r in P if key(r) not in have]; print("남은 것", len(P), flush=True)
    with ThreadPoolExecutor(6) as ex:
        for i, j in enumerate(as_completed([ex.submit(one, r) for r in P]), 1):
            try: out.append(j.result())
            except Exception as e: print("실패", type(e).__name__, str(e)[:80], flush=True)
            if i % 200 == 0: f.write_text(json.dumps(out, ensure_ascii=False)); print(i, "본문", sum(len(r["lines"]) > 200 for r in out), "사진", sum(bool(r.get("im")) for r in out), flush=True)
    f.write_text(json.dumps(out, ensure_ascii=False)); print("끝", len(out), "본문", sum(len(r["lines"]) > 200 for r in out), "사진", sum(bool(r.get("im")) for r in out))


if __name__ == "__main__":
    main()

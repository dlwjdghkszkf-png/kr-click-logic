"""유튜브 한국 채널에서 같은 채널 안의 많이 본 영상과 덜 본 영상 썸네일을 짝으로 모은다(긴 영상만, 앞뒤 이웃 대비 배수).
python3 scripts/yt_covers.py → work/formula/yt.json, work/formula/yt/<id>.jpg
"""
import collections, json, statistics as st, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
from collect import WORK
D = WORK / "formula"; (D / "yt").mkdir(parents=True, exist_ok=True)
Q = {"pet": ["고양이 집사 필수 정보", "수의사 고양이 건강", "강아지 고양이 행동 교정"], "health": ["의사가 말하는 혈압 당뇨", "건강 음식 의사", "관절 허리 통증 전문의"],
     "ai": ["직장인 챗GPT 활용법", "엑셀 업무 자동화 강의", "AI 부업 수익"], "stock": ["주식 시황 전망", "배당주 투자", "재테크 부동산 경제 이야기"],
     "celeb": ["연예인 근황", "연예 이슈 정리", "드라마 배우 비하인드"], "life": ["살림 꿀팁", "생활 상식 실험", "패션 코디 추천"]}


def flat(u, n):
    r = subprocess.run(["yt-dlp", "--no-update", "--flat-playlist", "-J", "--playlist-end", str(n), u], capture_output=True, text=True, timeout=70)
    try: return json.loads(r.stdout).get("entries") or []
    except ValueError: return []


def main():
    jobs = [(k, q) for k, v in Q.items() for q in v]; ch = collections.defaultdict(dict)
    for (k, _), es in zip(jobs, ThreadPoolExecutor(6).map(lambda j: flat(f"ytsearch30:{j[1]}", 30), jobs)):
        for e in es:
            if e.get("channel_id") and (e.get("view_count") or 0) > 20000 and (e.get("duration") or 0) > 120: ch[k].setdefault(e["channel_id"], [0, e.get("channel")])[0] += 1
    pick = [(k, c, v[1]) for k, d in ch.items() for c, v in sorted(d.items(), key=lambda x: -x[1][0])[:9]]
    out = []
    for (k, c, name), es in zip(pick, ThreadPoolExecutor(6).map(lambda p: flat(f"https://www.youtube.com/channel/{p[1]}/videos", 90), pick)):
        g = [e for e in es if (e.get("view_count") or 0) > 300 and (e.get("duration") or 0) > 100][4:]
        if len(g) < 30: continue
        for i, e in enumerate(g): e["rel"] = e["view_count"] / st.median(x["view_count"] for x in g[max(0, i - 12):i + 13] if x is not e)
        g.sort(key=lambda e: -e["rel"]); q = 6
        for a, b in zip(g[:q], g[-q:]): out.append({"sec": k, "ch": name, "win": a["id"], "lose": b["id"], "wt": a["title"], "lt": b["title"], "wr": round(a["rel"], 2), "lr": round(b["rel"], 2), "wv": a["view_count"], "lv": b["view_count"]})
    def img(i):
        try: (D / "yt" / f"{i}.jpg").write_bytes(urllib.request.urlopen(f"https://i.ytimg.com/vi/{i}/hqdefault.jpg", timeout=15).read()); return 1
        except Exception: return 0
    n = sum(ThreadPoolExecutor(12).map(img, [i for p in out for i in (p["win"], p["lose"])])); json.dump(out, open(D / "yt.json", "w"), ensure_ascii=False)
    print("채널", len({p["ch"] for p in out}), "짝", len(out), "사진", n, collections.Counter(p["sec"] for p in out))


if __name__ == "__main__": main()

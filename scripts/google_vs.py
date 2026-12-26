"""구글 뉴스가 위로 올린 제목과 네이버에서 많이 읽힌 제목은 무엇이 다른가. 구글 순서는 조회가 아니라 편성이라는 점에 주의."""
import json, re, statistics as st
from collect import WORK
from measure import F, load

MAP = {"BUSINESS": "경제", "WORLD": "세계", "TECHNOLOGY": "IT/과학", "SCIENCE": "IT/과학", "ENTERTAINMENT": "연예", "SPORTS": "스포츠", "HEALTH": "건강", "NATION": "사회"}
KEYS = ("따옴표 시작", "직접 말", "감춤", "뒤집힘", "금액", "가족", "감정 말", "해라·마라", "행사·발표")


def main():
    G = json.loads((WORK / "google.json").read_text()); R = [r for r in load() if r["src"] == "top" and (r["rank"] or 99) <= (30 if r["sec"] in ("연예", "스포츠") else 3)]; out = {}
    for t, s in MAP.items():
        g = [x["title"] for x in G if x["topic"] == t][:40]; n = [r["title"] for r in R if r["sec"] == s]; pc = lambda L, k: round(100 * st.mean(bool(re.search(F[k], x)) for x in L))
        out[t] = dict(naver=s, n=(len(g), len(n)), feat={k: (pc(g, k), pc(n, k)) for k in KEYS}); d = sorted(((k, *v) for k, v in out[t]["feat"].items()), key=lambda x: x[1] - x[2]); print(f"{t:<14}↔ {s:<6} 네이버가 더 많음:", ", ".join(f"{k} {b}:{a}" for k, a, b in d[:4] if b - a >= 5), "| 구글이 더 많음:", ", ".join(f"{k} {a}:{b}" for k, a, b in d[::-1][:2] if a - b >= 3))
    (WORK / "google_vs.json").write_text(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__": main()

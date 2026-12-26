"""분야마다 따로: 많이 본 제목 vs 같은 언론사 나머지 제목. 말의 쓰임 비율과 낱말 차이, 조회 크기, 구글과 겹침."""
import collections, json, math, re, statistics as st
from collect import WORK
from signals import BORING, HEALTH
F = {"따옴표 시작": r'^(\[.*?\])?\s*[“"‘\']', "직접 말": r'[“"]', "말줄임": r"…|\.\.|‥|···", "물음": r"\?|나요|을까|일까", "숫자": r"\d", "금액": r"\d[\d,.]*\s*(억|만\s?원|조|원|달러)", "나이": r"\d+\s?(세|살)\b|\d0대", "가족": r"아내|남편|엄마|아빠|부모|딸|아들|부부|결혼|이혼|남매|형제|시어머니|며느리|장모|♥|임신|출산",
     "감춤": r"이유|정체|비밀|알고 ?보니|이것|이 ?(곳|업종|음식|나라|직업|습관)|뭐길래|무슨|왜|의외의", "뒤집힘": r"했더니|는데[…\.\s]|인데[…\.\s]|더니[…\.\s]|줄 알았|라더니|지만|에도|대신|오히려|반전|사실은", "감정 말": r"충격|분노|눈물|울린|발칵|경악|황당|논란|시끌|뭇매|참혹|비극|참변|날벼락|결국|굴욕|씁쓸|소름|깜짝|허탈", "싸움": r"반발|전면전|저격|직격|규탄|비판|맞불|충돌|일침|때린|격돌|최후통첩|vs|경고", "죽음·범죄": r"사망|숨진|숨져|살해|시신|화재|추락|체포|구속|징역|폭행|흉기|실종|참사|음주", "외모·근황": r"근황|얼굴|몸매|성형|미모|다이어트|㎏|kg|비주얼|달라진|패션|드레스", "해라·마라": r"마세요|하세요|버리세요|드세요|조심|주의|먹지|하지 ?마|당장|꼭", "순위·최초": r"1위|최초|최고|최저|역대|사상|신기록|첫 ", "행사·발표": r"개최|협약|체결|선정|출시|모집|운영|추진|강화|지원|공모|MOU|수상|위촉|간담회|업무협약|오픈|공개", "한자": r"[李尹曺金朴文韓與野檢美中日北英獨佛]"}
STOP = set("있다 없다 한다 했다 위해 대한 통해 관련 오늘 내년 올해 지난 이번 최대 이상 연속 종합 단독 속보 가장 다시 우리 한국 모두 사람 때문".split())
words = lambda t: {re.sub(r"(으로|에서|에게|까지|부터|이라|라는|은|는|이|가|을|를|에|의|도|로|와|과|만)$", "", w) for w in re.findall(r"[가-힣]{2,}", t)} - STOP


def load():
    R = [r for w in ("top", "rest", "ent", "sports") for r in json.loads((WORK / f"{w}.json").read_text()) if r.get("aid") and not BORING.search(r["title"])]
    for r in R:
        if r["sec"] == "생활/문화" and HEALTH.search(r["title"]): r["sec"] = "건강"
    return R


def main():
    R = load(); G = [r for r in json.loads((WORK / "google.json").read_text())]; out = {}; ranked = {(r["oid"], r["aid"]) for r in R if r["src"] == "top"}
    gt = {"정치": "NATION", "경제": "BUSINESS", "사회": "NATION", "생활/문화": "TOP", "건강": "HEALTH", "세계": "WORLD", "IT/과학": "TECHNOLOGY", "연예": "ENTERTAINMENT", "스포츠": "SPORTS"}
    for s in gt:
        A = {(r["oid"], r["aid"]): r for r in R if r["sec"] == s and r["src"] == "top" and (r["rank"] or 99) <= (30 if s in ("연예", "스포츠") else 5)}; B = {(r["oid"], r["aid"]): r for r in R if r["sec"] == s and r["src"] == "rest" and (r["oid"], r["aid"]) not in ranked}
        P = {o for o, _ in A} & {o for o, _ in B}; a = collections.defaultdict(list); b = collections.defaultdict(list)
        for (o, _), r in A.items(): a[o].append(r["title"]); 
        for (o, _), r in B.items(): b[o].append(r["title"])
        w = {o: min(len(a[o]), len(b[o]), 12) for o in P}; W = sum(w.values()) or 1; rate = lambda d, p: 100 * sum(w[o] * st.mean(bool(re.search(p, t)) for t in d[o]) for o in P) / W
        f = {k: (round(rate(a, p)), round(rate(b, p))) for k, p in F.items()}; ta = [t for o in P for t in a[o]]; tb = [t for o in P for t in b[o]]
        ca, cb = collections.Counter(x for t in ta for x in words(t)), collections.Counter(x for t in tb for x in words(t)); z = lambda x: math.log((ca[x] + .5) / (len(ta) + 1)) - math.log((cb[x] + .5) / (len(tb) + 1))
        up = sorted((x for x in ca if ca[x] >= 4), key=lambda x: -z(x) * math.sqrt(ca[x]))[:22]; dn = sorted((x for x in cb if cb[x] >= 6), key=lambda x: z(x) * math.sqrt(cb[x]))[:14]
        v = sorted((r["views"] for r in A.values() if r["views"]), reverse=True); q = lambda p: v[int(len(v) * p)] if v else 0
        gg = [r for r in G if r["topic"] == gt[s]]; gw = [words(r["title"]) for r in gg]; day = max((r["day"] for r in A.values()), default=""); aw = [words(r["title"]) for r in R if r["src"] == "top" and r["day"] == day]; hit = sum(any(len(x & y) >= 3 for y in aw) for x in gw)
        out[s] = dict(top=len(ta), rest=len(tb), press=len(P), views=dict(p10=q(.1), mid=q(.5), p90=q(.9)), len=(st.median(map(len, ta)) if ta else 0, st.median(map(len, tb)) if tb else 0), feat=f, up=up, down=dn, google=dict(topic=gt[s], n=len(gg), overlap=hit))
        print(f"\n### {s}  많이 본 {len(ta)} / 나머지 {len(tb)} / 언론사 {len(P)}  조회 상위10% {q(.1):,} 중앙 {q(.5):,}  제목 길이 {out[s]['len']}  구글 {gt[s]} {len(gg)}건 중 네이버와 같은 사건 {hit}")
        print("  더 많음:", ", ".join(f"{k} {x}:{y}" for k, (x, y) in sorted(f.items(), key=lambda i: -(i[1][0] + 3) / (i[1][1] + 3)) if (x + 3) / (y + 3) >= 1.4)); print("  더 적음:", ", ".join(f"{k} {x}:{y}" for k, (x, y) in f.items() if (y + 3) / (x + 3) >= 1.4)); print("  뜨는 말:", " ".join(up)); print("  안 뜨는 말:", " ".join(dn))
    (WORK / "measure.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

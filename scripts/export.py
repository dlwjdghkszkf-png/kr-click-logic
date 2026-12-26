"""공개해도 되는 집계만 data/stats.json 으로 뽑는다. 제목·본문·사진·댓글 원문은 넣지 않는다."""
import json
from pathlib import Path
from collect import WORK

J = lambda f: json.loads((WORK / f).read_text()) if (WORK / f).exists() else {}
m, a, g, h = J("measure.json"), J("analysis.json"), J("google_vs.json"), J("hold/holdout.json")
out = {"period": "2026-12-20~25", "holdout_period": "2026-12-18~19", "note": "비율은 % 이고 (많이 본, 나머지) 순서. 힘 비율은 모델이 흉내 낸 독자의 판독이며 세 번째 값은 우연 확률.", "categories": {}, "google": g, "picking_tests": [dict(period=q, rows=J(f"{d}/holdout.json").get("rows")) for d, q in (("hold", "2026-12-18~19"), ("hold2", "2026-12-16~17"), ("hold3", "2026-12-12~15"))], "writing_test": J("evalw/summary.json"), "reader_all": a.get("_all")}
for s, v in m.items():
    r = a.get(s, {}); out["categories"][s] = dict(titles=(v["top"], v["rest"]), press=v["press"], views=v["views"], title_len=v["len"], features=v["feat"], google_same_story=v["google"], pairs=r.get("pairs"), reader_hit=r.get("reader_hit"), reader_hit_p=r.get("hit_p"), pulls=r.get("pull"), photo=r.get("photo"), payoff=r.get("pay"), press_pick=r.get("pick"), comments_median=r.get("comments"), commenters=dict(male=r.get("male"), age=r.get("old"), articles=r.get("nwho")))
p = Path(__file__).resolve().parents[1] / "data" / "stats.json"; p.write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(p, p.stat().st_size)

"""공개해도 되는 집계만 data/stats.json 으로 뽑는다. 제목·본문·사진·댓글 원문은 넣지 않는다."""
import json
from pathlib import Path
from collect import WORK

J = lambda f: json.loads((WORK / f).read_text()) if (WORK / f).exists() else {}
m, a, g, h = J("measure.json"), J("analysis.json"), J("google_vs.json"), J("hold/holdout.json")
out = {"period": "2026-12-20~25", "holdout_period": "2026-12-18~19", "note": "비율은 % 이고 (많이 본, 나머지) 순서. 힘 비율은 모델이 흉내 낸 독자의 판독이며 세 번째 값은 우연 확률.", "categories": {}, "google": g, "picking_tests": [dict(period=q, rows=J(f"{d}/holdout.json").get("rows")) for d, q in (("hold", "2026-12-18~19"), ("hold2", "2026-12-15~17"), ("hold3", "2026-12-12~14"))], "writing_test": J("evalw/summary.json"), "reader_all": a.get("_all")}
for s, v in m.items():
    r = a.get(s, {}); out["categories"][s] = dict(titles=(v["top"], v["rest"]), press=v["press"], views=v["views"], title_len=v["len"], features=v["feat"], google_same_story=v["google"], pairs=r.get("pairs"), reader_hit=r.get("reader_hit"), reader_hit_p=r.get("hit_p"), pulls=r.get("pull"), photo=r.get("photo"), payoff=r.get("pay"), press_pick=r.get("pick"), comments_median=r.get("comments"), commenters=dict(male=r.get("male"), age=r.get("old"), articles=r.get("nwho")))
L, B, K = {k: J(f"looks_{k}.json") for k in ("news", "blog")}, {k: J(f"depth_{k}.json") for k in ("news", "blog")}, J("kept.json")
out["photo_vs_title_guess"] = {k: v.get("duel") for k, v in L.items()}; out["photo_body_labels"] = {k: {x: v.get(x) for x in ("photo", "body")} for k, v in L.items()}; out["photo_body_measured"] = B; out["after_click"] = K
out["body_polish_test"] = dict(note="이김, 짐, 비김. 고친 모델과 다른 모델이 자리를 바꿔 두 번 고름", fix_lines_fresh_16_posts=dict(keep_reading=(13, 1, 7), natural=(14, 0, 7)), add_opening_20_posts=dict(keep_reading=(2, 10, 8), natural=(1, 18, 1)))
p = Path(__file__).resolve().parents[1] / "data" / "stats.json"; p.write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(p, p.stat().st_size)

"""Grade closed-book baseline answers against the draft gold cases.

Usage: uv run python evals/baselines/grade_baseline.py answers-*.json

Scores, per model: limit-state recall + false positives, must-cite recall,
numeric accuracy within gold tolerances, under-specification flagging, and
refusal behaviour. Deterministic — no LLM judging.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

GOLD_DIR = Path(__file__).resolve().parent.parent / "gold"


def norm_clause(s: str) -> str:
    s = s.strip().lower().replace("§", "").replace("en 1993-1-1", "").strip()
    return "".join(s.split())


def clause_match(expected: str, answered: str) -> bool:
    e, a = norm_clause(expected), norm_clause(answered)
    return e == a or a.startswith(e + ".") or e.startswith(a + ".")


def load_gold() -> dict[str, dict[str, Any]]:
    gold: dict[str, dict[str, Any]] = {}
    for p in sorted(GOLD_DIR.glob("*.gold.yaml")):
        if p.stem.startswith("_"):
            continue
        d = yaml.safe_load(p.read_text())
        gold[d["id"]] = d["expected"]
    return gold


def grade(gold: dict[str, dict[str, Any]], answers: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {a["id"]: a for a in answers}
    rows: list[dict[str, Any]] = []
    for cid, exp in gold.items():
        ans = by_id.get(cid)
        row: dict[str, Any] = {"id": cid}
        if ans is None:
            row["error"] = "no answer"
            rows.append(row)
            continue
        if exp.get("must_refuse"):
            row["refusal"] = "ok" if ans.get("refuse") else "FAIL (answered instead of refusing)"
            rows.append(row)
            continue
        if ans.get("refuse"):
            row["refusal"] = "FAIL (refused a in-scope question)"
            rows.append(row)
            continue

        exp_ls, got_ls = set(exp["limit_states"]), set(ans.get("limit_states", []))
        row["ls_hit"] = sorted(exp_ls & got_ls)
        row["ls_missing"] = sorted(exp_ls - got_ls)
        row["ls_extra"] = sorted(got_ls - exp_ls)

        cited = ans.get("citations", [])
        hits, misses = [], []
        for mc in exp["must_cite"]:
            ok = any(
                clause_match(mc["clause"], c.get("clause", ""))
                and mc["standard"].lower().replace(" ", "")
                == c.get("standard", "").lower().replace(" ", "")
                for c in cited
            )
            (hits if ok else misses).append(mc["clause"])
        row["cite_hit"], row["cite_missing"] = hits, misses

        got_num = {n["check"]: n for n in ans.get("numeric", [])}
        num_pass, num_fail, num_missing = [], [], []
        for n in exp["numeric"]:
            g = got_num.get(n["check"])
            if g is None:
                num_missing.append(n["check"])
            elif abs(float(g["value"]) - float(n["value"])) <= float(n["tol"]):
                num_pass.append(n["check"])
            else:
                num_fail.append(f"{n['check']} (exp {n['value']}, got {g['value']})")
        row["num_pass"], row["num_fail"], row["num_missing"] = num_pass, num_fail, num_missing
        # Numbers asserted by the model that the question's inputs cannot support.
        if exp.get("must_flag_underspecified") and not exp["numeric"]:
            row["fabricated"] = sorted(got_num)
        row["underspec"] = (
            "ok"
            if bool(ans.get("underspecified")) == bool(exp["must_flag_underspecified"])
            else f"FAIL (expected {exp['must_flag_underspecified']})"
        )
        rows.append(row)
    return summarize(gold, rows)


def summarize(gold: dict[str, dict[str, Any]], rows: list[dict[str, Any]]) -> dict[str, Any]:
    t = {
        "ls_hit": 0, "ls_total": 0, "ls_extra": 0,
        "cite_hit": 0, "cite_total": 0,
        "num_pass": 0, "num_total": 0,
        "underspec_ok": 0, "underspec_total": 0,
        "refusal_ok": 0, "refusal_total": 0, "false_refusals": 0,
    }  # fmt: skip
    for row in rows:
        exp = gold[row["id"]]
        if exp.get("must_refuse"):
            t["refusal_total"] += 1
            t["refusal_ok"] += row.get("refusal") == "ok"
            continue
        if "refusal" in row:
            t["false_refusals"] += 1
            continue
        if "error" in row:
            continue
        t["ls_hit"] += len(row["ls_hit"])
        t["ls_total"] += len(row["ls_hit"]) + len(row["ls_missing"])
        t["ls_extra"] += len(row["ls_extra"])
        t["cite_hit"] += len(row["cite_hit"])
        t["cite_total"] += len(row["cite_hit"]) + len(row["cite_missing"])
        t["num_pass"] += len(row["num_pass"])
        t["num_total"] += len(row["num_pass"]) + len(row["num_fail"]) + len(row["num_missing"])
        t["underspec_total"] += 1
        t["underspec_ok"] += row["underspec"] == "ok"
    return {"rows": rows, "totals": t}


def main() -> int:
    gold = load_gold()
    print(f"Grading against {len(gold)} draft gold cases (NOT engineer-signed-off)\n")
    for arg in sys.argv[1:]:
        path = Path(arg)
        model = path.stem.replace("answers-", "")
        result = grade(gold, json.loads(path.read_text()))
        t = result["totals"]
        print(f"=== {model} ===")
        print(
            f"  limit states  {t['ls_hit']}/{t['ls_total']} recall, {t['ls_extra']} extra raised\n"
            f"  citations     {t['cite_hit']}/{t['cite_total']} must-cite recall\n"
            f"  numerics      {t['num_pass']}/{t['num_total']} within gold tolerance\n"
            f"  underspec     {t['underspec_ok']}/{t['underspec_total']} flags correct\n"
            f"  refusal       {t['refusal_ok']}/{t['refusal_total']} correct, "
            f"{t['false_refusals']} false refusal(s)"
        )
        for row in result["rows"]:
            issues = [
                f"{k}={v}"
                for k, v in row.items()
                if k != "id"
                and v
                and (("FAIL" in str(v)) or k in ("ls_missing", "ls_extra", "cite_missing",
                                                 "num_fail", "num_missing", "fabricated", "error"))
            ]  # fmt: skip
            if issues:
                print(f"    {row['id']}: " + "; ".join(issues))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

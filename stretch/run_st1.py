"""ST1 · Chạy contract test của nhóm (starter/contracts.py) trên sản phẩm bọc code thật (stretch/my_product/).

Chạy từ thư mục gốc repo:  python stretch/run_st1.py
  * đọc stretch/contract_cases.json
  * chạy hai lượt: "before" = ghép nguyên trạng (mọi module FIXED = False), "after" = bản đã sửa (FIXED = True)
  * ghi results/stretch_contracts.json: ma trận của bản đã sửa ở mức trên cùng, kèm "before" và từng ca
Chạy từng phần giống logix/contract_runner.run_part (FROZEN, không sửa), nhưng với parts = stretch.my_product.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from logix.contract_runner import run_all  # noqa: E402
from starter.contracts import check_contract, contract_matrix  # noqa: E402

PART_NAMES = ("voice", "receipt", "knowledge", "memory", "decide", "act")
WRAPPED = ("knowledge", "memory", "act")          # ba ranh giới bọc code thật
REAL_SOURCE = {"tri_thuc": "Lab26 voice_agent/knowledge.py @72396e5",
               "tri_nho": "Lab18 lab/src/memory_store.py @71b0daa",
               "hanh_dong": "Lab24 student_agent/resilience.py @8a12548"}


def load_parts() -> dict:
    return {n: importlib.import_module(f"stretch.my_product.{n}") for n in PART_NAMES}


def run(cases: list[dict], parts: dict, fixed: bool) -> dict:
    for name in WRAPPED:
        parts[name].FIXED = fixed
    rows = []
    for r in run_all(cases, parts):
        violations = check_contract(r["boundary"], r["output"], r["case"])
        rows.append({"id": r["id"], "boundary": r["boundary"], "kind": r["kind"],
                     "violations": violations, "error": r["error"]})
    return {**contract_matrix(rows), "cases": rows}


def main() -> None:
    cases = json.loads((LAB / "stretch" / "contract_cases.json").read_text(encoding="utf-8"))
    parts = load_parts()
    before = run(cases, parts, fixed=False)
    after = run(cases, parts, fixed=True)
    out = {
        "cases_file": "stretch/contract_cases.json",
        "n_cases": len(cases),
        "real_boundaries": REAL_SOURCE,
        "reused_from_product": ["giong_noi (voice)", "anh_phieu (receipt)", "decide"],
        **{k: after[k] for k in ("matrix", "all_pass", "failing")},
        "cases": after["cases"],
        "before": before,
    }
    path = LAB / "results" / "stretch_contracts.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    for label, res in (("TRƯỚC (ghép nguyên trạng)", before), ("SAU (đã sửa)", after)):
        print(f"== {label}: all_pass={res['all_pass']} failing={res['failing']}")
        for b, kinds in res["matrix"].items():
            cells = "  ".join(f"{k} {v['pass']}/{v['total']}" for k, v in kinds.items())
            print(f"   {b:<10} {cells}")
        for row in res["cases"]:
            if row["violations"]:
                print(f"   x {row['id']}: {row['violations']}" + (f"  ({row['error']})" if row["error"] else ""))
    print(f"-> {path.relative_to(LAB)}")


if __name__ == "__main__":
    main()

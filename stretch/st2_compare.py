"""ST2 · So có cặp bản TRƯỚC ST2 (model đề xuất số tiền, code chặn trần) với bản SAU ST2 (code tính số tiền,
model chỉ đối chiếu), trên cùng manifest và cùng 3 seed.

Bản trước ST2 lấy từ git (commit e8e4da1, ngay trước commit ST2), chép ra thư mục tạm; bản sau là product/ hiện tại.
Chạy từ thư mục gốc repo:  python stretch/st2_compare.py
Ghi kết quả vào stretch/st2_compare.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_slice  # noqa: E402
from starter.attribution import failure_table  # noqa: E402
from starter.compare import mcnemar_exact_p, paired_table  # noqa: E402
from starter.full_chain import summarize_runs  # noqa: E402

PRE_ST2_COMMIT = "e8e4da1"
PARTS = ("__init__", "voice", "receipt", "knowledge", "memory", "decide", "act")
PACKS = {"my_slice": LAB / "data" / "my_slice", "P1": LAB / "tests" / "fixtures" / "P1",
         "P2": LAB / "tests" / "fixtures" / "P2"}
KEYS = ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95", "total_cost_vnd", "cost_per_solved_vnd")


def export_pre_st2(dst: Path) -> None:
    pkg = dst / "product_pre_st2"
    pkg.mkdir(parents=True)
    for name in PARTS:
        src = subprocess.run(["git", "show", f"{PRE_ST2_COMMIT}:product/{name}.py"], cwd=LAB,
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        (pkg / f"{name}.py").write_text(src, encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        export_pre_st2(Path(tmp))
        sys.path.insert(0, tmp)
        pre, post = load_parts("product_pre_st2"), load_parts("product")
        out: dict = {"pre_st2_commit": PRE_ST2_COMMIT, "seeds": [11, 22, 33], "packs": {}}
        pooled_pre: dict[str, bool] = {}
        pooled_post: dict[str, bool] = {}
        for name, path in PACKS.items():
            pack = load_slice(path)
            a, b = run_slice(pack, pre), run_slice(pack, post)
            sa, sb = summarize_runs(a), summarize_runs(b)
            pt = paired_table(sa["case_pass_hat_k"], sb["case_pass_hat_k"])
            out["packs"][name] = {
                "pre": {k: sa[k] for k in KEYS}, "post": {k: sb[k] for k in KEYS},
                "decide_runs_pre": failure_table(a)["DECIDE"], "decide_runs_post": failure_table(b)["DECIDE"],
                "paired": pt, "mcnemar_p": round(mcnemar_exact_p(pt["fixed"], pt["broken"]), 6)}
            if name != "my_slice":
                pooled_pre.update({f"{name}:{c}": v for c, v in sa["case_pass_hat_k"].items()})
                pooled_post.update({f"{name}:{c}": v for c, v in sb["case_pass_hat_k"].items()})
        pt = paired_table(pooled_pre, pooled_post)
        out["P1+P2_pooled"] = {"paired": pt, "mcnemar_p": round(mcnemar_exact_p(pt["fixed"], pt["broken"]), 6)}
    (LAB / "stretch" / "st2_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

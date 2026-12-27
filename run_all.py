"""One-click entry point for running the course project inside PyCharm.

In PyCharm, open this file and click the green Run button (or choose the shared
run configuration "0 · 一键运行全部"). It runs the geometry check and the full
10-seed GA experiment, then prints the headline results.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shaftcell.cli import main  # noqa: E402


def run() -> int:
    print("=" * 72)
    print("IRB 120 轴系装配工作站：几何校核 + 完整 10 种子 GA 实验")
    print("=" * 72)
    code = main(["verify"])
    if code:
        return code
    print("\n开始运行完整 GA 实验（通常约 30–60 秒）……")
    code = main(
        [
            "run",
            "--out",
            "out",
            "--seeds",
            "2026,2027,2028,2029,2030,2031,2032,2033,2034,2035",
            "--population",
            "80",
            "--generations",
            "140",
            "--random-samples",
            "600",
        ]
    )
    if code:
        return code
    summary = json.loads((ROOT / "out" / "summary.json").read_text(encoding="utf-8"))
    base = summary["baseline_sequential"]["metrics"]
    best = summary["ga_best"]["metrics"]
    print("\n" + "=" * 72)
    print("运行完成，主要结果：")
    print(f"  顺序基线 makespan : {base['makespan_s']:.3f} s")
    print(f"  GA 最优 makespan  : {best['makespan_s']:.3f} s")
    print(f"  产能提升           : {best['throughput_gain_vs_sequential_pct']:.2f}%")
    print(f"  机器人利用率       : {best['robot_utilization'] * 100:.2f}%")
    print("  结果文件：" + str(ROOT / "out" / "summary.json"))
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())

"""运行单个阶段，或从指定阶段连续构建。"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
steps = {
    "prepare": ["prepare"],
    "backtest": ["backtest"],
    "analyze": ["analyze", "features", "risk", "supplement", "mechanism", "verdict"],
    "lab": ["lab_data", "lab_summary", "lab"],
    "figures": ["report_charts", "lab_charts"],
    "report": ["publish"],
    "test": ["tests/verify_clone", "tests/verify_results", "tests/verify_lab"],
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("task", nargs="?", default="all", choices=["all","serve",*steps])
parser.add_argument("--from-stage", choices=steps, help="从该阶段开始，连续运行至核验")
args = parser.parse_args()
if args.from_stage and args.task != "all":
    parser.error("--from-stage 不能和单阶段命令同时使用")
for folder in ("results", "data/clone", "talk"):
    (root/folder).mkdir(exist_ok=True, parents=True)
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key]="1"
if args.task=="serve":
    os.execv(sys.executable,[sys.executable,str(root/"src/clone/lab.py"),"--serve"])
order=list(steps)
tasks=order[order.index(args.from_stage or "prepare"):] if args.task=="all" else [args.task]
for task in tasks:
    for name in steps[task]:
        print(name, flush=True)
        folder=root if name.startswith("tests/") else root/"src/clone"
        subprocess.run([sys.executable,"-u",str(folder/(name+".py"))],check=True,cwd=root)

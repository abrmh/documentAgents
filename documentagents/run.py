"""Run both agents in sequence: read the PDFs, then check the names.

Usage:
    python run.py documents/ --names names.txt
    python run.py documents/ --names names.txt --auto
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--names", type=Path)
    parser.add_argument("--auto", action="store_true")
    parser.add_argument("-o", "--out-dir", type=Path, default=Path("output"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    extracted = args.out_dir / "extracted.json"

    subprocess.run([sys.executable, str(HERE / "reader_agent.py"), str(args.folder),
                    "-o", str(extracted)], check=True)

    cmd = [sys.executable, str(HERE / "checker_agent.py"), str(extracted), "-o", str(args.out_dir)]
    if args.names:
        cmd += ["--names", str(args.names)]
    if args.auto:
        cmd += ["--auto"]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

COMMANDS = [
    [sys.executable, "-m", "pytest", "-v"],
    [sys.executable, "project_b/data_quality.py"],
    [sys.executable, "project_b/inject_corruption.py"],
    [sys.executable, "project_b/create_ground_truth.py"],
    [sys.executable, "project_b/rule_detector.py"],
    [sys.executable, "project_b/ml_detector.py"],
]

def main():
    for command in COMMANDS:
        print("\n" + "=" * 72)
        print("RUNNING:", " ".join(command))
        print("=" * 72, flush=True)
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode != 0:
            raise SystemExit(result.returncode)
    print("\nDeterministic local reproduction completed.")
    print("Note: Gemini LLM and hybrid API experiments are excluded because they require a live API key and incur rate-limit/latency variability.")

if __name__ == "__main__":
    main()

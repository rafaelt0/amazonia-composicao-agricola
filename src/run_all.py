"""Run the complete Section 5 empirical pipeline end-to-end."""

from __future__ import annotations

import subprocess
import sys

SCRIPTS = [
    "src/download_pam.py",
    "src/build_universe.py",
    "src/analysis_shapley.py",
    "src/analysis_municipal_mapbiomas.py",
    "src/analysis_costs.py",
    "src/generate_figures.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n{'=' * 72}\nRunning {script}\n{'=' * 72}")
        subprocess.run([sys.executable, script], check=True)
    print("\nAll scripts completed successfully!")


if __name__ == "__main__":
    main()

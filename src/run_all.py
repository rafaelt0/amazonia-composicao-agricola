"""Run the complete empirical pipeline end-to-end (PAM x MapBiomas)."""

from __future__ import annotations

import subprocess
import sys

SCRIPTS = [
    "src/download_pam.py",
    "src/download_geometries.py",
    "src/build_universe.py",
    "src/analysis_shapley.py",
    "src/analysis_municipal_mapbiomas.py",
    "src/analysis_extensions.py",
    "src/analysis_robustness_extra.py",
    "src/generate_figures.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n{'=' * 72}\nRunning {script}\n{'=' * 72}")
        subprocess.run([sys.executable, script], check=True)
    print("\nAll scripts completed successfully!")


if __name__ == "__main__":
    main()

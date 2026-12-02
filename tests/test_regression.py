"""
Regression test: with no forcing file and chem_mode = "loscar", the
modified model must reproduce the original iLOSCAR output.

tests/reference/ holds output written by the unmodified iLOSCAR code
(upstream commit c66cabe) for three runs:
    baseline_modern  modern steady state, no perturbation
    pulse_modern     1000 Pg C pulse, modern setup, climate feedback on
    pulse_paleo      3000 Pg C pulse, PETM (paleo + Tethys) setup

Run with:   python -m pytest tests/      (or: python tests/test_regression.py)
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from run_model import run  # noqa: E402

CASES = ["baseline_modern", "pulse_modern", "pulse_paleo"]
RTOL = 1e-9


def compare(case, out_root):
    out = run(os.path.join(REPO, "configs", case + ".json"), out_root, quiet=True)
    ref_dir = os.path.join(HERE, "reference", case)
    worst = 0.0
    for ref_file in sorted(glob.glob(os.path.join(ref_dir, "*.csv"))):
        name = os.path.basename(ref_file)
        a = pd.read_csv(ref_file).to_numpy(dtype=float)
        b = pd.read_csv(os.path.join(out, name)).to_numpy(dtype=float)
        assert a.shape == b.shape, f"{case}/{name}: shape {a.shape} vs {b.shape}"
        rel = np.max(np.abs(a - b) / np.maximum(np.abs(a), 1e-30))
        worst = max(worst, rel)
        assert rel <= RTOL, f"{case}/{name}: max relative difference {rel:.2e}"
    return worst


def test_matches_original(tmp_path=None):
    out_root = str(tmp_path) if tmp_path else os.path.join(REPO, "output", "regression")
    for case in CASES:
        worst = compare(case, out_root)
        print(f"{case:16s} identical to original (max rel. diff {worst:.1e})")


if __name__ == "__main__":
    test_matches_original()

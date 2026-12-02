"""
End-to-end test with the MOCK record in mock_data/ (synthetic, not real data).

record (Ma)  --record_to_forcing.py-->  forcing CSV  --model-->  output
Checks that what went in is what the model used, and that the output is sane.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from record_to_forcing import convert  # noqa: E402
from run_model import run              # noqa: E402


def test_mock_record_end_to_end(tmp_path):
    forc_file = os.path.join(str(tmp_path), "mock_eot.csv")
    forc = convert(os.path.join(REPO, "mock_data", "mock_eot_record.csv"), forc_file, smooth=3)

    # 1. conversion: 36 -> 32 Ma becomes 0 -> 4 Myr, all columns present
    assert forc.time.iloc[0] == 0 and np.isclose(forc.time.iloc[-1], 4e6)
    for c in ("Ca", "Mg", "SO4", "dT_deep", "dT_surf", "sealevel"):
        assert c in forc.columns

    # 2. run the model with it (paths in the config are relative to configs/)
    cfg = {"exp_name": "mock_eot", "FTYS": 1, "LOADFLAG": 1,
           "initfile": os.path.join(REPO, "iloscar", "petm_steady_myami.dat"),
           "pref": 500, "pcsi": 1000, "rrain": 6.7, "fsh": 4.5, "thc": 25,
           "d13cin": 2.0, "cac": 20e-3, "mgc": 30e-3, "t0": 0, "tfinal": 4e6,
           "forcing_file": forc_file, "chem_mode": "myami"}
    out = run(cfg, str(tmp_path), quiet=True)
    used = pd.read_csv(os.path.join(out, "forcing_used.csv"))

    # 3. the model used exactly the input time series
    for col_in, col_used, scale in [("Ca", "Ca_mmol_kg", 1), ("Mg", "Mg_mmol_kg", 1),
                                    ("SO4", "SO4_mmol_kg", 1), ("sealevel", "sealevel_m", 1),
                                    ("dT_deep", "dT_deep", 1)]:
        expect = np.interp(used.Age, forc.time, forc[col_in]) * scale
        assert np.allclose(used[col_used], expect, atol=1e-2), col_in  # file keeps 6 significant digits (times too)

    # 4. deep water temperature follows its target (12 C + dT_deep) after relaxing
    late = used.Age > 3.5e6
    target = 12.0 + used.dT_deep[late]
    assert np.all(np.abs(used.T_deep[late] - target) < 0.3)

    # 5. output is finite and physically sensible
    for f in ("pCO2_d13c.csv", "ccd.csv", "ph.csv", "dic.csv", "alk.csv"):
        d = pd.read_csv(os.path.join(out, f)).to_numpy(dtype=float)
        assert np.isfinite(d).all(), f
    ccd = pd.read_csv(os.path.join(out, "ccd.csv"), index_col=0)
    assert ((ccd.values > 0) & (ccd.values < 6500)).all()
    ph = pd.read_csv(os.path.join(out, "ph.csv"), index_col=0)
    assert ((ph.values > 7.0) & (ph.values < 8.5)).all()

    # 6. CCD as water depth = model-depth CCD + sea-level change
    ccdw = pd.read_csv(os.path.join(out, "ccd_water_depth.csv"), index_col=0)
    assert np.allclose(ccdw.values, ccd.values + used.sealevel_m.values[:, None])

    # 7. MyAMI factors move toward 1 as seawater becomes more modern
    assert used.F_K2_deep.iloc[-1] > used.F_K2_deep.iloc[0]

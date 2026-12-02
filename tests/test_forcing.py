"""Checks on the time-dependent parameters (time_forcing.py)."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "iloscar"))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from time_forcing import TimeForcing, CAM, MGM  # noqa: E402

GROUPS = {"surf": np.array([0, 1, 2]), "int": np.array([3, 4, 5]),
          "deep": np.array([6, 7, 8]), "hl": np.array([9])}
TCB = np.array([20, 20, 20, 10, 10, 10, 2, 2, 2, 2.0])


def write(tmp, text):
    p = os.path.join(tmp, "f.csv")
    with open(p, "w") as f:
        f.write(text)
    return p


def test_myami_is_one_for_modern_seawater(tmp_path):
    tf = TimeForcing(None, "myami", 0, 1e5, CAM, MGM, 1.0, GROUPS, 10)
    s = tf.state(5e4, TCB)
    assert np.allclose(s["kf"], 1, atol=1e-12)
    assert np.allclose(s["fkspc"], 1, atol=1e-12)


def test_interpolation_and_dT_groups(tmp_path):
    p = write(str(tmp_path), "time,Ca,Mg,dT,dT_deep,sealevel\n0,20,30,0,0,0\n100,10,50,2,1,-100\n")
    tf = TimeForcing(p, "loscar", 0, 100, CAM, MGM, 1.0, GROUPS, 10)
    s = tf.state(50, TCB)
    assert np.isclose(s["ca"], 15e-3) and np.isclose(s["mg"], 40e-3)
    assert np.isclose(s["dz"], -50)
    assert np.allclose(s["dT"][[0, 3, 9]], 1.0) and np.allclose(s["dT"][6:9], 1.5)
    s = tf.state(1e6, TCB)                 # held constant past the last row
    assert np.isclose(s["ca"], 10e-3)


def test_eocene_seawater_lowers_constants(tmp_path):
    # Eocene-like seawater (high Ca, low Mg, low SO4) -> smaller K1, K2, Ksp
    p = write(str(tmp_path), "time,Ca,Mg,SO4\n0,20,30,14\n")
    tf = TimeForcing(p, "myami", 0, 1e5, CAM, MGM, 1.0, GROUPS, 10)
    s = tf.state(0, TCB)
    assert (s["kf"][1] < 1).all() and (s["kf"][2] < 1).all() and (s["fkspc"] < 1).all()


def test_constant_modern_forcing_reproduces_original(tmp_path):
    from run_model import run
    for mode in ("loscar", "myami"):
        out = run(os.path.join(REPO, "configs", f"modern_constant_{mode}.json"), str(tmp_path), quiet=True)
        a = pd.read_csv(os.path.join(HERE, "reference", "baseline_modern", "pCO2_d13c.csv"))
        b = pd.read_csv(os.path.join(out, "pCO2_d13c.csv"))
        assert np.allclose(np.interp(a.Age, b.Age, b.pCO2), a.pCO2, rtol=1e-8)

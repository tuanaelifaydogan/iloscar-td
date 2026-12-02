#!/usr/bin/env python3
"""
Run iLOSCAR from the command line (no web interface).

Usage
-----
    python scripts/run_model.py configs/baseline_modern.json

The config is a JSON file holding the same parameters as the iLOSCAR web
forms (see README).  Any parameter left out gets the iLOSCAR default.
Time-dependent forcing is switched on with "forcing_file" (a CSV, see
forcing/README.md) and the chemistry scheme with "chem_mode"
("loscar" = original linear Ca/Mg corrections, "myami" = MyAMI/Pitzer
seawater-specific equilibrium constants).
"""
import json
import os
import sys
import timeit

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MODEL_DIR = os.path.join(REPO, "iloscar")
sys.path.insert(0, MODEL_DIR)

DEFAULTS = {
    # mode table
    "FTYS": 0, "FSED": 1, "LOADFLAG": 1, "tsnsflag": 0, "svstart": 0,
    "RUN_TYPE": 1,
    # model table
    "t0": 0, "tfinal": 2e5, "pref": 280, "pcsi": 280,
    "fepl": 0.8, "eph": 1.8, "rrain": 6.1, "fsh": 1,
    "fsi0": 5e12 / 1e12, "finc0": 12, "d13cin": 1.5, "d13cvc": -4.0,
    "thc": 20, "cac": 10.3e-3, "mgc": 53e-3, "sclim": 3, "nsi": 0.2,
    "ncc": 0.4,
    # carbon input
    "cinpflag": 0, "cinp": 1000, "dccinp": -55, "tcin0": 0, "tcspan": 6000,
    # files
    "initfile": "preind_steady.dat", "cinpfile": "", "svfile": "steady_out.dat",
    # NEW: time-dependent parameters
    "forcing_file": None,
    "chem_mode": "loscar",
}


def _abs(path, base):
    if path is None or path == "" or os.path.isabs(path):
        return path
    for root in (base, REPO, MODEL_DIR):
        cand = os.path.join(root, path)
        if os.path.exists(cand):
            return os.path.abspath(cand)
    return os.path.abspath(os.path.join(base, path))


def run(config, out_root=None, quiet=False):
    """Run one experiment. `config` is a dict or a path to a JSON file.
    Returns the path of the output folder."""
    base = os.getcwd()
    if isinstance(config, str):
        base = os.path.dirname(os.path.abspath(config))
        with open(config) as f:
            config = json.load(f)
    params = dict(DEFAULTS)
    params.update(config)
    params["fsi0"] = float(params["fsi0"])

    for key in ("initfile", "cinpfile", "forcing_file"):
        params[key] = _abs(params[key], base)

    out_root = os.path.abspath(out_root or os.path.join(REPO, "output"))
    os.makedirs(out_root, exist_ok=True)
    params["exp_name"] = os.path.join(out_root, params.get("exp_name", "experiment"))
    if params["svstart"]:
        params["svfile"] = os.path.join(params["exp_name"] + "_" + os.path.basename(params["svfile"]))

    import iLOSCAR_backend as be  # imported late so sys.path is set

    start = timeit.default_timer()
    _, status = be.init_start(params)
    if status != "Success":
        raise RuntimeError("init_start failed; check the input files")
    _, y, t = be.model_run(0)
    be.wo_results(y, t)
    if not quiet:
        print(f"{os.path.basename(params['exp_name'])}: {timeit.default_timer() - start:.1f} s "
              f"-> {params['exp_name']}")
    return params["exp_name"]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    run(sys.argv[1], out)

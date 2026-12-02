#!/usr/bin/env python3
"""
Turn a proxy-style record (ages in Ma, oldest first or not) into an iLOSCAR
forcing file (time in years from the start of the run).

Usage
-----
    python scripts/record_to_forcing.py mock_data/mock_eot_record.csv forcing/mock_eot.csv

Expected input columns (any subset, besides age_Ma):
    age_Ma, Ca_mmol_kg, Mg_mmol_kg, SO4_mmol_kg,
    deep_T_anomaly_C, surface_T_anomaly_C, sealevel_m

Mapping to forcing columns:
    oldest age -> time 0, younger ages -> later times
    Ca_mmol_kg -> Ca      Mg_mmol_kg -> Mg      SO4_mmol_kg -> SO4
    deep_T_anomaly_C    -> dT_deep and dT_hl  (deep water forms at high latitude)
    surface_T_anomaly_C -> dT_surf and dT_int
    sealevel_m          -> sealevel

Options:
    --smooth N   running mean over N points before writing (default 1 = none)
"""
import argparse

import pandas as pd

MAP = {
    "Ca_mmol_kg": ["Ca"], "Mg_mmol_kg": ["Mg"], "SO4_mmol_kg": ["SO4"],
    "deep_T_anomaly_C": ["dT_deep", "dT_hl"],
    "surface_T_anomaly_C": ["dT_surf", "dT_int"],
    "sealevel_m": ["sealevel"],
}


def convert(src, dst, smooth=1):
    rec = pd.read_csv(src, comment="#")
    if "age_Ma" not in rec.columns:
        raise ValueError("input needs an 'age_Ma' column")
    rec = rec.sort_values("age_Ma", ascending=False).reset_index(drop=True)
    out = pd.DataFrame({"time": (rec["age_Ma"].iloc[0] - rec["age_Ma"]) * 1e6})
    for col, targets in MAP.items():
        if col in rec.columns:
            v = rec[col]
            if smooth > 1:
                v = v.rolling(smooth, center=True, min_periods=1).mean()
            for t in targets:
                out[t] = v.round(4)
    with open(dst, "w") as f:
        f.write(f"# made by record_to_forcing.py from {src}\n")
        f.write(f"# time 0 = {rec['age_Ma'].iloc[0]} Ma, "
                f"end = {rec['age_Ma'].iloc[-1]} Ma\n")
        out.to_csv(f, index=False)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("record")
    ap.add_argument("forcing")
    ap.add_argument("--smooth", type=int, default=1)
    a = ap.parse_args()
    o = convert(a.record, a.forcing, a.smooth)
    print(f"wrote {a.forcing}: {len(o)} rows, {o.time.iloc[-1]/1e6:.2f} Myr, columns {list(o.columns[1:])}")

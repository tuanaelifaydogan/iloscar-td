#!/usr/bin/env python3
"""Make the summary figures in figures/ from runs in output/ and tests/reference/.

Run the experiments first (scripts/run_all.sh), then:
    python scripts/make_figures.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "output")
REF = os.path.join(REPO, "tests", "reference")
FIG = os.path.join(REPO, "figures")
os.makedirs(FIG, exist_ok=True)

C = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # fixed categorical order
TXT, GRID = "#191919", "#e6e6e6"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": "#999999", "axes.labelcolor": TXT,
    "xtick.color": "#666666", "ytick.color": "#666666", "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 2, "legend.frameon": False,
})


def load(run, ref=False):
    d = os.path.join(REF if ref else OUT, run)
    r = {k: pd.read_csv(os.path.join(d, f), index_col=0) for k, f in [
        ("atm", "pCO2_d13c.csv"), ("ccd", "ccd.csv"),
        ("surf", "Surface_dic_alk_d13c_ph.csv"), ("tcb", "tcb.csv")]}
    f = os.path.join(d, "forcing_used.csv")
    r["forc"] = pd.read_csv(f, index_col=0) if os.path.exists(f) else None
    return r


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), dpi=160)
    plt.close(fig)
    print("wrote figures/" + name)


# 1 -- regression: modified model (no forcing) vs original --------------------
orig, new = load("pulse_paleo", ref=True), load("regression/pulse_paleo")
fig, ax = plt.subplots(1, 2, figsize=(8, 3))
for a, key, col, lab in [(ax[0], "atm", "pCO2", "Atmospheric pCO$_2$ (ppmv)"),
                         (ax[1], "ccd", "Pacific", "Pacific CCD (m)")]:
    a.plot(orig[key].index / 1e3, orig[key][col], color=C[0], lw=4, label="original iLOSCAR")
    a.plot(new[key].index / 1e3, new[key][col], color=C[1], lw=1.5, ls="--", label="modified, no forcing")
    a.set_xlabel("Time (kyr)"); a.set_ylabel(lab)
ax[1].invert_yaxis()
ax[0].legend()
fig.suptitle("Check: with forcing off, the modified model reproduces the original (3000 Pg C, PETM setup)",
             fontsize=9, color=TXT)
save(fig, "fig1_regression_check.png")

# 2 -- temperature and sea level, modern setup --------------------------------
base, warm, sl = load("baseline_modern", ref=True), load("warming_4C"), load("sealevel_fall_120m")
fig, ax = plt.subplots(1, 3, figsize=(10, 3))
runs = [(base, "no forcing", C[0], "-"), (warm, "+4 °C warming", C[1], "-"),
        (sl, "120 m sea-level fall", C[2], "--")]
for r, lab, c, ls in runs:
    ax[0].plot(r["tcb"].index / 1e3, r["tcb"].iloc[:, 6], color=c, ls=ls, label=lab)
    ax[1].plot(r["atm"].index / 1e3, r["atm"]["pCO2"], color=c, ls=ls, label=lab)
    ax[2].plot(r["ccd"].index / 1e3, r["ccd"]["Atlantic"], color=c, ls=ls, label=lab)
ax[0].set_ylabel("Deep Atlantic T (°C)"); ax[1].set_ylabel("pCO$_2$ (ppmv)")
ax[2].set_ylabel("Atlantic CCD, model depth (m)"); ax[2].invert_yaxis()
for a in ax: a.set_xlabel("Time (kyr)")
ax[1].legend()
save(fig, "fig2_temperature_sealevel_modern.png")

# 3 -- seawater composition: constants and response, loscar vs myami ----------
lo, my = load("seawater_transition_loscar"), load("seawater_transition_myami")
fig, ax = plt.subplots(1, 3, figsize=(10, 3))
f = my["forc"]
for col, lab, c in [("F_K1_deep", "K$_1$", C[0]), ("F_K2_deep", "K$_2$", C[1]),
                    ("F_Kspc_deep", "K$_{sp}$ calcite", C[2])]:
    ax[0].plot(f.index / 1e6, f[col], color=c, label=lab)
ax[0].set_ylabel("K(seawater t) / K(modern)\nMyAMI, deep water")
ax[0].legend()
for r, lab, c, ls in [(lo, "original Ca/Mg corrections", C[0], "-"),
                      (my, "MyAMI seawater constants", C[1], "--")]:
    ax[1].plot(r["surf"].index / 1e6, r["surf"]["surface_dic"], color=c, ls=ls, label=lab)
    ax[2].plot(r["ccd"].index / 1e6, r["ccd"]["Pacific"], color=c, ls=ls, label=lab)
ax[1].set_ylabel("Surface DIC (mmol/kg)"); ax[2].set_ylabel("Pacific CCD (m)")
ax[2].invert_yaxis(); ax[1].legend()
for a in ax: a.set_xlabel("Time (Myr)")
fig.suptitle("Ca 20→10.3, Mg 30→53, SO$_4$ 14→28 mmol/kg between 1 and 9 Myr (PETM setup)",
             fontsize=9, color=TXT)
save(fig, "fig3_seawater_composition.png")

# 4 -- PETM-style pulse with the two chemistry schemes ------------------------
po, pm = load("pulse_paleo", ref=True), load("pulse_paleo_myami")
fig, ax = plt.subplots(1, 3, figsize=(10, 3))
for r, lab, c, ls in [(po, "original Ca/Mg corrections", C[0], "-"),
                      (pm, "MyAMI seawater constants", C[1], "--")]:
    ax[0].plot(r["atm"].index / 1e3, r["atm"]["pCO2"], color=c, ls=ls, label=lab)
    ax[1].plot(r["surf"].index / 1e3, r["surf"]["surface_pH"], color=c, ls=ls, label=lab)
    ax[2].plot(r["ccd"].index / 1e3, r["ccd"]["Pacific"], color=c, ls=ls, label=lab)
ax[0].set_ylabel("pCO$_2$ (ppmv)"); ax[1].set_ylabel("Surface pH"); ax[2].set_ylabel("Pacific CCD (m)")
ax[2].invert_yaxis(); ax[0].legend()
for a in ax: a.set_xlabel("Time (kyr)")
fig.suptitle("3000 Pg C over 6 kyr, Eocene seawater (Ca 20, Mg 30, SO$_4$ 14 mmol/kg)",
             fontsize=9, color=TXT)
save(fig, "fig4_carbon_pulse_chemistry.png")

# 5 -- illustrative EOT forcing ----------------------------------------------
e = load("eot_example_myami")
fig, ax = plt.subplots(1, 3, figsize=(10, 3))
f = e["forc"]
ax[0].plot(f.index / 1e3, f["T_deep"], color=C[0], label="deep water T (°C)")
ax[0].plot(f.index / 1e3, f["T_surf"], color=C[1], ls="--", label="low-lat surface T (°C)")
ax[0].set_ylabel("Temperature (°C)"); ax[0].legend()
ax[1].plot(f.index / 1e3, f["sealevel_m"], color=C[2])
ax[1].set_ylabel("Sea-level change (m)")
for col, c, ls in [("Atlantic", C[0], "-"), ("Indian", C[1], "--"), ("Pacific", C[2], "-."), ("Tetheys", C[3], ":")]:
    ax[2].plot(e["ccd"].index / 1e3, e["ccd"][col], color=c, ls=ls, label=col.replace("Tetheys", "Tethys"))
ax[2].set_ylabel("CCD, model depth (m)"); ax[2].invert_yaxis(); ax[2].legend(fontsize=8)
for a in ax: a.set_xlabel("Time (kyr)")
fig.suptitle("Illustrative Eocene–Oligocene forcing: cooling, 70 m sea-level fall, less shelf carbonate (MyAMI)",
             fontsize=9, color=TXT)
save(fig, "fig5_eot_example.png")

# 6 -- mock dataset end-to-end check ----------------------------------------
if os.path.exists(os.path.join(OUT, "mock_eot")):
    m = load("mock_eot")
    rec = pd.read_csv(os.path.join(REPO, "mock_data", "mock_eot_record.csv"), comment="#")
    f = m["forc"]
    age = 36.0 - f.index / 1e6
    fig, ax = plt.subplots(1, 3, figsize=(10, 3))
    ax[0].plot(rec.age_Ma, rec.Mg_mmol_kg / rec.Ca_mmol_kg, "o", ms=4, color=C[0], label="mock record")
    ax[0].plot(age, f["MgCa"], color=C[1], label="used by model")
    ax[0].set_ylabel("Seawater Mg/Ca (mol/mol)"); ax[0].legend()
    ax[1].plot(rec.age_Ma, 12 + rec.deep_T_anomaly_C, "o", ms=4, color=C[0], label="mock record (12 °C + anomaly)")
    ax[1].plot(age, f["T_deep"], color=C[1], label="model deep T")
    ax[1].set_ylabel("Deep-water T (°C)"); ax[1].legend(fontsize=8, loc="center left")
    for col, c, ls in [("Atlantic", C[0], "-"), ("Pacific", C[2], "-.")]:
        ax[2].plot(36.0 - m["ccd"].index / 1e6, m["ccd"][col], color=c, ls=ls, label=col)
    ax[2].set_ylabel("CCD, model depth (m)"); ax[2].invert_yaxis(); ax[2].legend()
    for a in ax:
        a.set_xlabel("Age (Ma)"); a.invert_xaxis()
    fig.suptitle("MOCK data test: synthetic record in, forcing the model actually used, model CCD out",
                 fontsize=9, color=TXT)
    save(fig, "fig6_mock_data_test.png")

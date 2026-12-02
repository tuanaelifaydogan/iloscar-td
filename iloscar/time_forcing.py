"""
time_forcing.py  --  time-dependent parameters for iLOSCAR

Part of the Derry Lab (Cornell) modification of iLOSCAR that replaces
selected fixed model parameters with functions of time.

What can vary with time
-----------------------
Read from a CSV file (one row per time point, linear interpolation in
between, values held constant outside the time range):

    column      unit      meaning
    ---------   -------   -----------------------------------------------
    time        yr        model time (same clock as t0 / tfinal)
    Ca          mmol/kg   seawater calcium
    Mg          mmol/kg   seawater magnesium
    SO4         mmol/kg   seawater sulfate (used by chem_mode = "myami")
    dT          deg C     temperature change applied to every box
    dT_surf     deg C     ... low-latitude surface boxes only
    dT_int      deg C     ... intermediate boxes only
    dT_deep     deg C     ... deep boxes only (all deep boxes share it)
    dT_hl       deg C     ... high-latitude surface box only
    sealevel    m         sea-level change relative to the model
                          bathymetry (+ = higher sea level = more
                          pressure at the sea floor)
    fsh         -         shelf/deep CaCO3 rain ratio (shelf flooding)

Every column except `time` is optional.  A missing column means "use the
constant value from the run configuration" (cac, mgc, modern SO4, 0, fsh).
dT_* columns are added on top of dT.

How temperature works
---------------------
Each box keeps its own temperature.  The forcing shifts the temperature the
box relaxes toward (tcb0 + climate-sensitivity term + dT), with the original
LOSCAR relaxation times (20 / 200 / 1000 yr for surface / intermediate /
deep).  The three deep boxes share one temperature, as in LOSCAR.

Seawater-specific equilibrium constants (chem_mode)
---------------------------------------------------
The empirical constants in LOSCAR (Mehrbach/Lueker K1 K2, Mucci Ksp, ...)
are "conditional" constants fitted in modern seawater.  When the major-ion
composition of seawater changes, the activity coefficients of the ions
change too, so the conditional constants have to be recalculated.

    "loscar"  the original LOSCAR treatment: linear Ca/Mg sensitivities of
              K1 and K2 (Ben-Yaakov & Goldhaber 1973) and a linear Mg/Ca
              slope on Kspc (ALPKC).  SO4 is ignored.  This is the original
              model, only with Ca and Mg allowed to change over time.

    "myami"   correction factors from the MyAMI ion-interaction (Pitzer)
              model (Hain et al. 2015, GBC; pymyami implementation by
              O. Branson).  For every time point the model computes
              F = K(seawater at time t) / K(modern seawater) for K0, K1, K2,
              KB, KW, Kspc and Kspa, as a function of temperature, Ca, Mg and
              SO4, and multiplies LOSCAR's empirical constants by F.  The
              factors are tabulated once at start-up on a (time x
              temperature) grid and interpolated during the run.
"""

import numpy as np
import pandas as pd

# modern reference composition used by LOSCAR (mol/kg)
CAM = 10.3e-3
MGM = 53.0e-3
SO4M = 28.2352e-3     # mean ocean water SO4 in MyAMI (Sal = 35)
ALPKC = 0.0833        # LOSCAR Mg/Ca slope on Kspc

# order of the K factors passed to fcsys():  K0, K1, K2, KB, KW
KF_NAMES = ("K0", "K1", "K2", "KB", "KW")

_T_GRID = np.linspace(-5.0, 45.0, 51)    # deg C, 1 degree spacing
_N_TIME = 401                            # time nodes for the MyAMI table


class TimeForcing:
    """Holds the time series and returns the model parameters at time t."""

    def __init__(self, forcing_file, chem_mode, t0, tfinal, cac, mgc, fsh,
                 groups, nb, sal=34.72):
        chem_mode = (chem_mode or "loscar").lower()
        if chem_mode not in ("loscar", "myami"):
            raise ValueError("chem_mode must be 'loscar' or 'myami'")
        self.chem_mode = chem_mode
        self.nb = nb
        self.sal = sal
        self.fsh0 = fsh

        if forcing_file:
            df = pd.read_csv(forcing_file, comment="#")
            df.columns = [c.strip() for c in df.columns]
            if "time" not in df.columns:
                raise ValueError(f"{forcing_file}: needs a 'time' column")
            df = df.sort_values("time").reset_index(drop=True)
        else:
            df = pd.DataFrame({"time": [t0, tfinal]})
        self.table = df
        self.tk = df["time"].to_numpy(dtype=float)

        def col(name, default, scale=1.0):
            if name in df.columns:
                return df[name].to_numpy(dtype=float) * scale
            return None if default is None else np.full(len(df), float(default))

        self.ca = col("Ca", cac, 1e-3) if "Ca" in df.columns else col("Ca", cac)
        self.mg = col("Mg", mgc, 1e-3) if "Mg" in df.columns else col("Mg", mgc)
        self.so4 = col("SO4", SO4M, 1e-3) if "SO4" in df.columns else col("SO4", SO4M)
        self.sl = col("sealevel", 0.0)
        self.fsh = col("fsh", fsh)

        # which pieces are actually forced (used to keep the original code
        # path whenever a piece is not)
        self.has_temp = any(c in df.columns for c in
                            ("dT", "dT_surf", "dT_int", "dT_deep", "dT_hl"))
        self.has_sealevel = "sealevel" in df.columns
        self.has_fsh = "fsh" in df.columns
        if chem_mode == "loscar" and "SO4" in df.columns:
            print("time_forcing: SO4 column ignored with chem_mode='loscar' "
                  "(use chem_mode='myami')")

        # temperature offsets per box: (n_knots, NB)
        base = col("dT", 0.0)
        dtv = np.repeat(base[:, None], nb, axis=1)
        for name, idx in (("dT_surf", groups["surf"]), ("dT_int", groups["int"]),
                          ("dT_deep", groups["deep"]), ("dT_hl", groups["hl"])):
            if name in df.columns:
                dtv[:, idx] += df[name].to_numpy(dtype=float)[:, None]
        self.dtv = dtv

        if chem_mode == "myami":
            self._build_myami_table(t0, tfinal)

    # ------------------------------------------------------------------
    def _interp(self, t, arr):
        return np.interp(t, self.tk, arr)

    def _build_myami_table(self, t0, tfinal):
        import pymyami

        tt = np.unique(np.concatenate([
            np.linspace(min(t0, tfinal), max(t0, tfinal), _N_TIME),
            self.tk[(self.tk >= min(t0, tfinal)) & (self.tk <= max(t0, tfinal))]]))
        ca = self._interp(tt, self.ca)
        mg = self._interp(tt, self.mg)
        so4 = self._interp(tt, self.so4)

        T2, CA = np.meshgrid(_T_GRID, ca)            # shape (ntime, nT)
        _, MG = np.meshgrid(_T_GRID, mg)
        _, S4 = np.meshgrid(_T_GRID, so4)
        sal = np.full_like(T2, 35.0)  # MyAMI ion inputs are at S = 35

        x = pymyami.calculate_seawater_correction(
            Sal=sal, TempC=T2, Ca=CA, Mg=MG, SO4=S4)
        ref = pymyami.calculate_seawater_correction(
            Sal=sal[:1], TempC=T2[:1], Ca=np.full_like(T2[:1], CAM),
            Mg=np.full_like(T2[:1], MGM), SO4=np.full_like(T2[:1], SO4M))

        names = KF_NAMES + ("KspC", "KspA")
        # F relative to LOSCAR's modern seawater (=1 exactly at modern values)
        self.myami_t = tt
        self.myami_F = np.stack([np.asarray(x[n]) / np.asarray(ref[n]) for n in names])
        self.myami_names = names

    def _myami_factors(self, t, tcb):
        """Factors (7, NB) at time t for box temperatures tcb."""
        tt = self.myami_t
        j = int(np.clip(np.searchsorted(tt, t) - 1, 0, len(tt) - 2))
        w = (t - tt[j]) / (tt[j + 1] - tt[j])
        w = min(max(w, 0.0), 1.0)
        Ft = (1 - w) * self.myami_F[:, j, :] + w * self.myami_F[:, j + 1, :]
        return np.vstack([np.interp(tcb, _T_GRID, Ft[k]) for k in range(Ft.shape[0])])

    # ------------------------------------------------------------------
    def state(self, t, tcb):
        """All time-dependent parameters at time t.

        tcb: box temperatures (deg C), length NB.
        Returns a dict:
            ca, mg, so4   mol/kg
            dz            m, sea-level change
            fsh           shelf rain factor
            dT            (NB,) temperature offset of the relaxation target
            ca_lin, mg_lin  Ca, Mg passed to LOSCAR's own linear K1/K2
                          correction (= CAM, MGM in myami mode, which turns
                          that correction off)
            kf            (5, NB) multipliers for K0, K1, K2, KB, KW
            fkspc, fkspa  (NB,) multipliers for Kspc and Kspa
        """
        tcb = np.asarray(tcb, dtype=float)
        ca = float(self._interp(t, self.ca))
        mg = float(self._interp(t, self.mg))
        so4 = float(self._interp(t, self.so4))
        s = {
            "ca": ca, "mg": mg, "so4": so4,
            "dz": float(self._interp(t, self.sl)),
            "fsh": float(self._interp(t, self.fsh)),
            "dT": np.array([np.interp(t, self.tk, self.dtv[:, b]) for b in range(self.nb)]),
        }
        if self.chem_mode == "myami":
            F = self._myami_factors(t, tcb)
            s["ca_lin"], s["mg_lin"] = CAM, MGM
            s["kf"] = np.ascontiguousarray(F[:5])
            s["fkspc"] = np.ascontiguousarray(F[5])
            s["fkspa"] = np.ascontiguousarray(F[6])
        else:
            s["ca_lin"], s["mg_lin"] = ca, mg
            s["kf"] = np.ones((5, len(tcb)))
            s["fkspc"] = np.full(len(tcb), loscar_kspc_factor(ca, mg))
            s["fkspa"] = np.ones(len(tcb))
        return s


def loscar_kspc_factor(ca, mg):
    """Original LOSCAR Mg/Ca correction of Kspc (1 for modern seawater)."""
    if ((abs((ca - CAM) / CAM)) > 0) or ((abs((mg - MGM) / MGM)) > 0):
        return 1 - ALPKC * (MGM / CAM - mg / ca)
    return 1.0

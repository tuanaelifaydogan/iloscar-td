# iLOSCAR-TD: iLOSCAR with time-dependent parameters

This is a modified version of [iLOSCAR](https://github.com/Shihan150/iloscar) (Li, Zeebe & Zhang 2024), the Python version of the LOSCAR carbon-cycle model (Zeebe 2012). In the original model, seawater chemistry, temperature and sea level are fixed. Here they can change through time.

Undergraduate research project in the Derry Lab, Cornell University (Fall 2026).
Author: Tuana Elif Aydogan · Mentor: Dr. Louis Derry

## What's new

* **Seawater Ca, Mg and SO4 can change over time.** In the original model they're fixed. You can also pick how the carbonate equilibrium constants respond to those changes:
  * `chem_mode: "loscar"` uses the original LOSCAR corrections: linear Ca/Mg terms on K1, K2 and Kspc. SO4 isn't used.
  * `chem_mode: "myami"` calculates **new seawater-specific constants** with the MyAMI Pitzer ion-interaction model (Hain et al. 2015, via `pymyami`). Activity coefficients in seawater are far from 1, and they change when the major ions change. The model recalculates K0, K1, K2, KB, KW, Kspc and Kspa for the seawater at each time step and each box temperature.
* **Temperature can change over time.** Each box still has its own temperature, and all deep boxes share one. Each box relaxes toward `tcb0 + climate-sensitivity term + dT(t)`, using LOSCAR's own surface, intermediate and deep timescales.
* **Sea level can change over time.** It shifts the pressure of every box and every sediment level, so it moves calcite saturation and the CCD. The shelf/deep carbonate rain factor `fsh` can also change over time.
* **Command-line runner** (`scripts/run_model.py`) that uses a JSON config, so you don't need the web interface.
* **Tests** check that the model with no forcing gives exactly the same output as the original. There are also tests for the forcing code.

With no forcing file and `chem_mode: "loscar"`, the code follows the original path. The output is identical to the original, with a maximum difference of 0 across all saved fields.

**New here? Start with [docs/HOW_TO_USE.md](docs/HOW_TO_USE.md).**

## Quick start

```bash
pip install -r requirements.txt
python scripts/run_model.py configs/warming_4C.json      # results -> output/warming_4C/
python -m pytest tests                                   # ~40 s
bash scripts/run_all.sh                                  # every experiment + figures
```

A config looks like this. Any parameter you leave out gets the iLOSCAR default (see `scripts/run_model.py`):

```json
{
  "exp_name": "eot_example_myami",
  "FTYS": 1, "LOADFLAG": 1, "initfile": "petm_steady_myami.dat",
  "pcsi": 1000, "rrain": 6.7, "fsh": 4.5, "thc": 25, "cac": 20e-3, "mgc": 30e-3,
  "t0": 0, "tfinal": 1500000,
  "forcing_file": "../forcing/eot_example.csv",
  "chem_mode": "myami"
}
```

Forcing files are simple CSVs. The column list is in [`forcing/README.md`](forcing/README.md).

Each run writes the usual iLOSCAR output files. Forced runs also write:
* `forcing_used.csv`: the Ca, Mg, SO4, sea level, temperatures and K factors the model actually used
* `ccd_water_depth.csv`: the CCD corrected for the sea-level change

## Repository layout

| path | contents |
|---|---|
| `iloscar/iLOSCAR_backend.py` | model; changes marked in the update log at the top |
| `iloscar/time_forcing.py` | **new**: time series and MyAMI constant tables |
| `iloscar/petm_steady_myami.dat` | **new**: PETM-setup steady state spun up with MyAMI constants |
| `configs/`, `forcing/` | experiment setups and forcing time series |
| `scripts/` | runner, run-all script, figure script |
| `tests/` | regression test against original output (`tests/reference/`) + forcing tests |
| `figures/` | result figures |
| `docs/HOW_TO_USE.md` | **step-by-step guide** |
| `docs/SUMMARY.md` | written summary of changes and results |
| `mock_data/` | synthetic (fake) proxy record used to test the pipeline |
| `docs/ORIGINAL_iLOSCAR_README.md` | original iLOSCAR documentation (web app, inverse mode) |

The original web app (`iloscar/app.py`) still works. It doesn't expose the new options, so time-dependent runs go through the command-line runner.

## Citation

Please cite the original model when using this code:
Zeebe (2012) *GMD* 5, 149–166; Li, Zeebe & Zhang (2024) *Global and Planetary Change* 236, 104413.
For MyAMI: Hain et al. (2015) *Global Biogeochemical Cycles* 29, 517–533.

MIT License (original copyright Shihan Li; modifications © 2026 T. E. Aydogan).

# How to use iLOSCAR-TD, step by step

This guide goes from installing the code to running your own experiment. Each section ends with a short **"What to say"** note you can use when you explain the project.

---

## Step 1. Get the code and install it

```bash
git clone https://github.com/<your-username>/iloscar-td.git
cd iloscar-td
pip install -r requirements.txt
```

You need Python 3.9 or newer. `pymyami` is the package that calculates the seawater-specific equilibrium constants.

> **What to say:** "It's a fork of iLOSCAR, the Python version of Zeebe's LOSCAR carbon-cycle box model. I added a module that lets the parameters that used to be constant change through time."

---

## Step 2. Check that it works

```bash
python -m pytest tests
```

You should see `6 passed` after about a minute. The tests check three things:

| test | what it shows |
|---|---|
| `test_regression.py` | With the new features off, the output is **identical** to the original iLOSCAR (I saved original output in `tests/reference/`). So I didn't break anything. |
| `test_forcing.py` | The time series are read and interpolated correctly, the MyAMI factors are exactly 1 for modern seawater, and Eocene seawater lowers K1, K2 and Ksp. |
| `test_mock_dataset.py` | Full pipeline on a **mock dataset**: a fake proxy record goes in, the model runs, and the test checks that the model used exactly those values and gave sensible output. |

> **What to say:** "The first thing I did was make sure the modified model reproduces the original exactly when nothing is forced. Then I tested the new parts on their own, and then end-to-end on a synthetic dataset."

---

## Step 3. Run one experiment

```bash
python scripts/run_model.py configs/warming_4C.json
```

Results go to `output/warming_4C/`. Each run uses two small files:

**1. A config file** (`configs/warming_4C.json`). This file holds the run settings. They're the same settings you'd type into the iLOSCAR web app.

```json
{
  "exp_name": "warming_4C",
  "FTYS": 0, "LOADFLAG": 1, "initfile": "preind_steady.dat",
  "t0": 0, "tfinal": 200000,
  "forcing_file": "../forcing/warming_4C.csv",
  "chem_mode": "loscar"
}
```

- `FTYS`: 0 = modern ocean, 1 = paleo ocean with the Tethys
- `initfile`: the steady state the run starts from
- `t0`, `tfinal`: the start and end time, in years
- `forcing_file`: **new.** The time series to apply.
- `chem_mode`: **new.** `"loscar"` keeps the original constants. `"myami"` gives seawater-specific constants.

**2. A forcing file** (`forcing/warming_4C.csv`). It's just a table:

```
time,dT
0,0
10000,4
200000,4
```

This one means: warm every box by 4 °C over the first 10,000 years, then hold it there. The model draws straight lines between the rows.

> **What to say:** "You describe how a parameter changes with a simple CSV: a time column and one column per parameter. The model interpolates between the rows while it runs."

---

## Step 4. Know what each forcing column does (and the science behind it)

| column | what changes in the model | why it matters (from our meeting) |
|---|---|---|
| `Ca`, `Mg`, `SO4` (mmol/kg) | seawater major-ion composition | Ions with long residence times still changed over the Cenozoic. Activity = concentration × activity coefficient, and the coefficients are far from 1 in seawater. So the equilibrium constants change. |
| `dT`, `dT_surf`, `dT_int`, `dT_deep`, `dT_hl` (°C) | the temperature each box relaxes toward | Each reservoir has its own temperature, and all deep boxes share one. Warmer water holds less CO2, and CaCO3 is *more* soluble in cold water. |
| `sealevel` (m) | pressure in every box and at the sea floor | Higher pressure makes CaCO3 more soluble and moves the CCD. |
| `fsh` | how much CaCO3 is buried on shelves vs. the deep sea | Sea-level fall exposes the shelves. That changes carbonate delivery to the deep sea, which moves the CCD (the depth where delivery matches dissolution). |

**The two chemistry modes:**
- `"loscar"`: the original model's simple straight-line corrections for Ca and Mg. It ignores sulfate.
- `"myami"`: new constants calculated for the seawater at each time step. They come from the MyAMI Pitzer model, which computes activity coefficients from the full ion composition, sulfate included. The model works out "K for this seawater ÷ K for modern seawater" and multiplies LOSCAR's constants by it.

> **What to say:** "The empirical constants are fitted to modern seawater. They're not the textbook free-energy values, so they're only right for modern composition. For other compositions I calculate new constants with an ion-interaction model, the way Hain et al. 2015 did."

---

## Step 5. Look at the results

Each run folder has CSV files you can open in Excel or R. The most useful ones:

| file | contents |
|---|---|
| `pCO2_d13c.csv` | atmospheric CO2 and δ13C over time |
| `ccd.csv` | CCD in each ocean basin |
| `Surface_dic_alk_d13c_ph.csv` | surface DIC, alkalinity, δ13C, pH |
| `tcb.csv` | temperature of every box |
| `forcing_used.csv` | **new:** the exact Ca, Mg, SO4, sea level, temperatures and K factors the model used |
| `ccd_water_depth.csv` | **new:** CCD corrected for sea-level change |

To remake all the figures in `figures/`:

```bash
bash scripts/run_all.sh        # about 5 minutes: runs every experiment, the regression test and the figures
```

---

## Step 6. Use your own data (the mock dataset shows how)

`mock_data/mock_eot_record.csv` is a **made-up** record. It looks like proxy data across the Eocene–Oligocene transition, 36–32 Ma, sampled every 100 kyr, with noise added. It isn't real data. I made it to test the pipeline.

```
age_Ma,Ca_mmol_kg,Mg_mmol_kg,SO4_mmol_kg,deep_T_anomaly_C,surface_T_anomaly_C,sealevel_m
36.0,20.09,...
```

1. **Convert ages in Ma to model time** (oldest sample = year 0). Use `--smooth 3` for a 3-point running mean:
   ```bash
   python scripts/record_to_forcing.py mock_data/mock_eot_record.csv forcing/mock_eot.csv --smooth 3
   ```
2. **Run it:**
   ```bash
   python scripts/run_model.py configs/mock_eot.json
   ```
3. **Check it.** Open `output/mock_eot/forcing_used.csv` and compare it with your record. Or look at `figures/fig6_mock_data_test.png`: the dots are the record and the lines are what the model used.

For real data, make a CSV with the same column names, run these same three steps, and copy `configs/mock_eot.json` with a new `exp_name`.

> **What to say:** "I built a converter so a proxy record in Ma can drive the model directly. I tested it end to end on a synthetic dataset where I know the right answer. The test checks the model used exactly the input values, that deep-water temperature follows the forcing, and that every output stays finite and in a realistic range."

---

## Step 7. Starting from the right steady state

A run should start from a steady state that matches its seawater and chemistry mode. Otherwise the model drifts at the start for reasons that have nothing to do with your forcing.

- modern ocean: `preind_steady.dat`
- PETM/Eocene ocean with the original constants: `petm_steady.dat`
- PETM/Eocene ocean with MyAMI constants (Ca 20, Mg 30, SO4 14): `petm_steady_myami.dat` (I made this one with `configs/spinup_paleo_myami.json`, a 20 Myr spin-up)

For a new seawater composition, copy `configs/spinup_paleo_myami.json`, change the forcing file, and run it. The run saves a new `*_steady.dat` you can start from.

---

## The 30-second version

1. iLOSCAR keeps seawater chemistry, temperature and sea level fixed. I made them functions of time, read from a CSV.
2. For changing seawater, I added seawater-specific equilibrium constants from an ion-activity model (MyAMI), because the standard constants only hold for modern seawater.
3. With the new features off, the model reproduces the original exactly. The new features behave in physically expected directions, and a mock dataset runs end to end.
4. First result: Eocene seawater changes K2 by about 17% and Ksp by about 11%. At steady state that mostly changes the ocean's DIC and pH, not pCO2 or the CCD, because weathering sets those.

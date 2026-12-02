# Summary of changes and results

**Project:** Modifying LOSCAR so that fixed parameters can be time-dependent functions (Derry Lab, Fall 2026)
**Deliverable:** software, due Dec 10 · Tuana Elif Aydogan

## 1. What I changed

In iLOSCAR, seawater Ca and Mg are fixed numbers (`cac`, `mgc`). Sulfate isn't included at all. Box temperatures only change through the CO2 climate-sensitivity term, and the sea floor sits at a fixed pressure. I made these things functions of time:

| parameter | before | now |
|---|---|---|
| Ca, Mg | constant | time series |
| SO4 | not included | time series (MyAMI mode) |
| box temperatures | tcb0 + climate sensitivity | + prescribed dT(t), by box group |
| pressure / sea level | fixed bathymetry | + sea-level change dz(t) |
| shelf rain factor `fsh` | constant | time series |
| equilibrium constants | empirical modern-seawater K's + linear Ca/Mg terms | optional MyAMI seawater-specific K's |

**Why new equilibrium constants?** The thermodynamic constant of a reaction uses ion *activities*, where activity = concentration × activity coefficient. In seawater the activity coefficients are far from 1. The constants LOSCAR uses (Mehrbach/Lueker K1 and K2, Mucci Ksp) are fitted to modern seawater. They aren't the textbook free-energy values, and they're only right for modern composition. Ca, Mg and SO4 have long residence times, but they have still changed a lot over the Cenozoic. So the constants need new estimates for each seawater composition. In `myami` mode, the model computes K(seawater at time t) / K(modern seawater) with the MyAMI Pitzer model. It builds that table once at the start of a run, over a grid of time × temperature (−5 to 45 °C). It then multiplies LOSCAR's constants by these factors in every box. The factors equal exactly 1 for modern seawater.

**Code changes** (all in `iloscar/`):
* `time_forcing.py` (new). It reads the forcing CSV and interpolates it in time. It builds the MyAMI tables and returns the model parameters at each time.
* `iLOSCAR_backend.py`:
  * `derivs()` asks for the seawater state at time t.
  * `fcsys`, `fkspc` and `fkspa` take the K multipliers.
  * The sediment routines (`funcsed`, `funcsedt`) use the time-dependent Ca, Ksp factor and sea level. Before, they used the fixed `cac`/`mgc`.
  * Temperature relaxation targets include dT(t).
  * The output routine recalculates CO3, pH and Ω with the seawater at each output time.
  * When nothing is forced, the original code path runs.

## 2. Testing

* **Regression test (`tests/test_regression.py`).** I saved output from the unmodified code for three runs:
  * modern steady state
  * modern 1000 Pg C pulse
  * PETM-setup 3000 Pg C pulse

  The modified code reproduces every output file with **zero difference** (Fig. 1).
* **Consistency checks (`tests/test_forcing.py`):**
  * A forcing file that holds modern seawater constant gives the same result as no forcing file, in both chemistry modes.
  * MyAMI factors are 1 for modern seawater.
  * Interpolation, the box-group temperature offsets and the hold-past-last-row behavior work.
* **Physical sanity checks** (modern setup, Fig. 2):
  * **+4 °C warming:** pCO2 rises from 280 to 322 ppmv because CO2 is less soluble in warm water. Surface pH falls from 8.17 to 8.11. The Atlantic CCD *deepens* by about 120 m because calcite is less soluble in warmer water. Both match the expected directions.
  * **120 m sea-level fall:** the sea floor has less pressure on it, so calcite is less soluble. The CCD deepens about 30 m on the model bathymetry, and pCO2 rises slightly (+3.5 ppmv).

## 3. Results

**Eocene seawater changes the constants a lot.** For Ca 20, Mg 30 and SO4 14 mmol/kg (vs. modern 10.3 / 53 / 28.2) in deep water, MyAMI gives:
* K1 × 0.92
* K2 × 0.83
* Kspc × 0.89

The K1 change comes mostly from low **sulfate**. With modern SO4, K1 barely changes (× 1.00). The original LOSCAR scheme can't capture this because it ignores SO4.

**Steady state.** I spun up a new PETM-setup steady state with MyAMI constants (`petm_steady_myami.dat`). pCO2 still ends at 1000 ppmv because silicate weathering pins it to `pcsi`. The ocean adjusts instead:
* Surface DIC is about 10% higher (2.15 vs. 1.96 mmol/kg).
* Surface pH is 0.07 higher (7.735 vs. 7.665).
* The CCD barely moves (within about 25 m), which fits the CCD being set where carbonate supply balances dissolution.

**Carbon pulse (Fig. 4).** I ran 3000 Pg C over 6 kyr with Eocene seawater. With MyAMI constants:
* Peak pCO2 is slightly lower (1755 vs. 1778 ppmv).
* The pH drop is a little smaller (−0.20 vs. −0.21).
* Pacific CCD shoaling is similar (about 550 m vs. 530 m).

So the constants matter more for the baseline ocean state than for the size of the PETM-type response.

**Seawater transition (Fig. 3).** I changed the ions from Eocene to modern values over 8 Myr. This is a time-compressed demo. Both chemistry modes end in the same state, as they should. Along the way, surface DIC differs by up to about 0.2 mmol/kg, and the Pacific CCD path differs by up to about 20 m.

**Illustrative Eocene–Oligocene transition (Fig. 5).** The forcing is:
* deep and high-latitude water cool by 4 °C, surface and intermediate water by 2 °C
* sea level falls 70 m
* `fsh` drops from 4.5 to 3

All of these ramp in over 300 kyr. The CCD deepens by about 175 m in the Atlantic, about 100 m in the Pacific and about 850 m in the Tethys. The observed EOT deepening of about 1 km in the Pacific is much larger. With these placeholder inputs, cooling and shelf-to-basin shift alone don't explain it in this model. That's a good question to bring to lab meeting.

## 4. Limitations and next steps

* Box volumes and areas stay fixed when sea level changes. Only pressure (and `fsh`, if given) responds. ±100 m is about 3% of mean ocean depth.
* Salinity is constant. In MyAMI mode, the ions I don't force (Na, K, Cl, …) stay at modern values.
* The Eocene ion values and the EOT forcing are placeholder estimates. They should be replaced with the records the lab wants to use.
* Inverse mode and the web app run unchanged. Time-dependent forcing is only exposed through the command-line runner and is tested for forward runs.
* Possible next steps:
  * make weathering parameters (`fsi0`, `finc0`) time-dependent
  * tie `fsh` to a hypsometric curve instead of prescribing it
  * run the full Cenozoic seawater record on its real timescale

## References

Hain, M. P., et al. (2015), *Global Biogeochemical Cycles* 29, 517–533 · Horita, J., et al. (2002), *GCA* 66, 3733–3756 · Li, S., Zeebe, R. E., & Zhang, S. (2024), *Global and Planetary Change* 236, 104413 · Lowenstein, T. K., et al. (2001), *Science* 294, 1086–1088 · Zeebe, R. E. (2012), *GMD* 5, 149–166 · Coxall, H. K., et al. (2005), *Nature* 433, 53–57.

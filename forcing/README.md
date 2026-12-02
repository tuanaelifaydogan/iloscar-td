# Forcing files

A forcing file is a CSV with a `time` column (years, same clock as `t0`/`tfinal`)
plus any of the columns below. Rows are linearly interpolated; values are held
constant before the first row and after the last. Lines starting with `#` are comments.

| column | unit | what it changes |
|---|---|---|
| `Ca`, `Mg`, `SO4` | mmol/kg | seawater major ions (SO4 only matters with `chem_mode: "myami"`) |
| `dT` | °C | temperature target of every box |
| `dT_surf`, `dT_int`, `dT_deep`, `dT_hl` | °C | extra change for low-lat surface / intermediate / deep / high-lat boxes (added to `dT`) |
| `sealevel` | m | sea-level change; adds pressure to every box and sediment level |
| `fsh` | – | shelf vs. deep CaCO3 rain factor |

Any column you leave out stays at the value in the run config (`cac`, `mgc`,
modern SO4 = 28.24 mmol/kg, no temperature change, no sea-level change, `fsh`).

| file | used for |
|---|---|
| `modern_constant.csv` | consistency check (must match the original model) |
| `warming_4C.csv` | +4 °C everywhere over 10 kyr |
| `sealevel_fall_120m.csv` | 120 m sea-level fall over 20 kyr |
| `eocene_seawater.csv` | constant Eocene seawater (Ca 20, Mg 30, SO4 14) for the MyAMI spin-up |
| `seawater_transition.csv` | Eocene → modern ions over 8 Myr (time-compressed demo) |
| `mock_eot.csv` | made from the MOCK record in `mock_data/` by `scripts/record_to_forcing.py` |
| `eot_example.csv` | illustrative Eocene–Oligocene transition (cooling, sea-level fall, less shelf carbonate) |

The Eocene values are starting estimates from fluid-inclusion reconstructions
(e.g. Lowenstein et al. 2001; Horita et al. 2002) and should be swapped for whatever
record the lab prefers.

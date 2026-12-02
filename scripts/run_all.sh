#!/usr/bin/env bash
# Run every experiment in configs/, the tests, and remake the figures.
set -e
cd "$(dirname "$0")/.."
python scripts/run_model.py configs/spinup_paleo_myami.json
cp output/spinup_paleo_myami_steady.dat iloscar/petm_steady_myami.dat
python scripts/record_to_forcing.py mock_data/mock_eot_record.csv forcing/mock_eot.csv --smooth 3
for c in modern_constant_loscar modern_constant_myami warming_4C sealevel_fall_120m \
         pulse_paleo_myami seawater_transition_loscar seawater_transition_myami \
         eot_example_loscar eot_example_myami mock_eot; do
  python scripts/run_model.py configs/$c.json
done
python tests/test_regression.py
python scripts/make_figures.py

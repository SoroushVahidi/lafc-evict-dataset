# Replay from archived prospective arrays

To fit and score public inputs, follow the [checkout procedure](../../prospective-reader/README.md). The interface below takes previously produced arrays.

From the **checkout or extracted ZIP root**, create the array environment, then change to the directory containing replay.py. Replace the input path with the directory containing the authorized index. Use a fresh destination on the first run; verified cell checkpoints support resuming the direct engine.

    python3.12 -m venv .array-env
    .array-env/bin/python -m pip install -r examples/prospective/requirements.lock
    cd examples/prospective
    ../../.array-env/bin/python replay.py /path/to/authorized/arrays /path/to/array-results

To run only the deterministic fixtures, use `../../.array-env/bin/python test_replay.py`. Input files require separate authorized access. An input directory contains index.json with a cells list. Each cell specifies window, family, capacity, and a files mapping from t.npy, H4.npz, H8.npz and H16.npz to their SHA-256 digests. Files reside under WINDOW/CAPACITY/. t is an increasing one-dimensional integer array in the guarded range 40000 ≤ t and t+16 < 50000. Each NPZ contains only integral y, l and g arrays of shape (len(t), capacity). y is the sealed victim loss. l and g are logistic and HGB ranks increasing with preference for eviction; resident columns run oldest first. HGB ranks already reflect nine-decimal rounding before dense ranking. The same times identify decisions across horizons within a cell.

The command rebuilds strict-pair credits from these labels and ranks. It writes 240 cell/horizon/contrast rows, 120 conditional sampling laws, exact weighting summaries and a seal. It runs deterministic fixtures and can resume verified cell checkpoints. Use a new output directory for changed code or data. S1 is uniform over all pairs, S6 over strict pairs. A true tie has no winning direction. Empty S1 samples abstain; S6 is undefined if the strict frame is empty. Floating-point Fourier inversion resolves ordinary probabilities to the documented absolute tolerance, with limited relative accuracy for very small tails. The comparison with the original guarded-frame direction uses separate archived forecasts. This package does not produce windows, raw labels, fitted scores or new samples.

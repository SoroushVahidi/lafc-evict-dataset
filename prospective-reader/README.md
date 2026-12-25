# Reproduce prospective scoring from request windows

This checkout fits both learned scorers from published candidate rows. A full run recovers pre-trigger LRU states, all forced-victim losses, dense ranks and pair credits for the five registered prospective windows. Its output is distinct from count arithmetic or guarded calibration.

## Setup and inputs

From the repository root, change to `prospective-reader/` for the setup, fetch and scoring commands below. The producer enforces both exact Python patch versions. Use Linux x86-64 with libzstd, CPython 3.12.3 for prospective scoring, and CPython 3.11.17 for the released logistic recipe. Use a fresh output directory you control. Allow at least 8 GiB free disk space in addition to the 1.1 GiB public cache. The programs use one numerical thread for numerical libraries and up to two DuckDB threads in the historically pinned logistic fitter.

```sh
python3.12 -m venv .prospective
.prospective/bin/python -m pip install --only-binary=:all: -r requirements.txt
python3.11 -m venv .logistic
.logistic/bin/python -m pip install --only-binary=:all: -r logistic/environment.lock
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_OPT=0
.prospective/bin/python code/test_full.py
```

Keep NUMBA_OPT=0 for the fixture and full run. This setting passed the fixture in an isolated environment where LLVM optimization crashed. It changes compilation settings and retains the scoring and comparison rules.

Stage the immutable [five-family v1.0 cache](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/37173bc96de2a615455bf9713bb90d846156af29) using the [root reader environment](../docs/reader-guide.md#start-with-one-decision). From prospective-reader/:

    (cd .. && .venv/bin/python reproduce.py acquire --cache public-cache)

This places checksums.sha256 and 168 candidate partitions under ../public-cache for the command below.

```sh
mkdir objects
.prospective/bin/python code/windows.py fetch metakv objects/meta-prefix.zst
.prospective/bin/python code/windows.py fetch wiki2018 objects/wiki-prefix.gz
```

The two public prefixes reconstruct the MetaKV and Wiki windows. For Twemcache use the [three versioned key windows](data/twemcache-v1/README.md) included in the checkout. Check their compressed and ordered digests with `.prospective/bin/python code/test_subset.py`. To use the complete source instead, replace `--twemcache-subset data/twemcache-v1` below with `--twemcache-input /path/to/cluster26.sort.sample100.zst`. Both routes use the same ordered-input hashes. Only the three projected key sequences are included.

## Full run

```sh
.prospective/bin/python code/full_panel.py \
  --logistic-python .logistic/bin/python --cache ../public-cache \
  --metakv objects/meta-prefix.zst --wiki objects/wiki-prefix.gz \
  --twemcache-subset data/twemcache-v1 \
  --out generated
```

The same command resumes a stopped run. The logistic fit checkpoints each input cell. The three boosters are freshly trained when unfinished cells remain. Existing score cells are reused only if code, data, model fingerprints and every file digest match. A finished run rechecks its complete seal. Do not reuse a directory whose integrity checks failed. Generated arrays, fit samples and weights are local outputs; they are unnecessary for running the supplied-count calculator.

Integer credit rows are in exact.csv. Window-level signed masses, probability laws and rational percentage-point gaps are in window-steps.csv, laws.csv and weights.json. progress.json records completed cells, measured elapsed time and throughput. Each signed step represents the difference of twice-credits among unequal-cost pairs. A prediction tie earns one twice-credit. Positive logistic–recency differences favor logistic. S1 draws over all pair opportunities; S6 conditions on strict support. Wiki has undefined targets where strict support is empty. The equal-family calculation first averages the window gaps in each informative family, then weights the families equally.

## Source and scoring conventions

Use half-open offsets in **qualifying logical requests**, retaining duplicates and original order. MetaKV selects [50000,100000) nonempty CSV keys after the header. Wiki selects [50000,100000) English title rows, one request per valid row without count expansion. Its January 2024 hourly object corresponds to the later prospective export. The Wiki hour and Twemcache acquisition object for the historical June 2026 label build remain unresolved. Twitter selects [1550000,1600000), [250000,300000) and [400000,450000) from the stripped second field of each seven-column data row. metadata/windows.json pins all five 50,000-ID sequences.

Warm each capacity 32, 64, 128 and 256 from the first request. At every full miss with 40000 ≤ t < 49984, use oldest-first residents. Force each victim, admit the triggering page, then count misses on its next 4, 8 or 16 requests under LRU. Candidate features use rank, normalized rank, recency, oldest indicator, relative recency and recent request and hit rates. Logistic uses the released public-ID orientation, training and validation tickets, noncentered feature differences, regularization grid and validation rule in logistic/recipe.py and compare.py. HGB uses PCG64 seed 20261222, family order Alibaba Block, MetaCDN, MetaKV, Twitter, Wiki, then ascending capacity. Select up to 320 chronological training and 128 validation groups, sharing the 16-request guard at role boundaries. Score both 7- and 15-leaf models with 80 boosting iterations, seed 7. Select by decision-weighted validation regret, equal-cell mean absolute error and smallest leaf count. Rank negative predicted loss rounded to nine decimals. No archived scorer or selected parameter is a producer input.

## Independent verification

Run compare_panel.py in a **separate environment after producer exit and sealing** only if you have authorized access to the original per-cell arrays, per-event resident identities, archived credit tables and independent reference outputs. Its interface is `--panel generated --archive /path/to/archived-panel --reference /path/to/reference-results --steps /path/to/reference-window-steps.csv --out comparison`. It reports per-field array comparisons, independent unordered-pair enumeration, comparison of integer counts and probability discrepancies. The comparator is optional for generating results. It is kept outside the producer mount. Exact historical S0 selection and June source provenance are separate questions.

The secondary/ modules expose a horizon rollout and native SIEVE/LRU functions for reader-supplied streams. They are outside the prospective full-panel command.

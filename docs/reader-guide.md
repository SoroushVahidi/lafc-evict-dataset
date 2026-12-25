# Finite-horizon reader

*LAFC-Evict: Structural Limits and Sampling Reliability in Finite-Horizon Eviction Supervision*

[Dataset overview, releases, citation and contact](../README.md). Run reader.py commands from the checkout or the extracted reader ZIP.

Smoke, the real example, guarded refitting and guarded count arithmetic work in either distribution. Pair export, source reconstruction, prospective scoring and window weighting require the checkout. Use the pinned five-family dataset v1.0; the unversioned Hub branch is legacy Wiki-only. See [source terms](../THIRD_PARTY_DATA.md).

### Start with one decision

From either distribution’s root, use the standard library. Two synthetic decisions give one strict pair and one scorer disagreement. Smoke checks 4,224 forced-victim comparisons and executes the notebook code cells. The separately reported 3,168-loss timestamp check used a different validator.

    python3.12 reader.py smoke

Smoke was tested with CPython 3.12.3. The smoke wrapper does not enforce a Python minor version.

For the real example and guarded comparison, use CPython 3.11.17 on Linux x86-64. The non-smoke reader checks Python 3.11 and the pinned numerical package versions. Use the tested patch release below. Guarded refitting always runs certificates and requires g++ with C++17 and IEC 559 long double with at least 64 significand bits (tested with GCC 13.3 and glibc 2.39). The example needs no compiler.

    python3.11 -m venv .venv
    .venv/bin/python -m pip install --only-binary=:all: -r examples/guarded-coverage/dependency.lock
    .venv/bin/python reader.py example --cache public-cache --out example-results

The example fetches a pinned manifest (28,425 bytes) and one Alibaba Block test shard (1,218,368 bytes). It prints the 32 residents in oldest-first order and their stored and replayed losses. At request 16,448, K=32 and H=4 there are 31 minimizers and 31 unequal-cost pairs. Read `example-results/real-example.json` for the incoming page, four requests, released endpoints, regenerated vector and every strict pair of zero-based ranks. Only uniquely compatible ordered LRU transitions qualify. Raw upstream requests are a separate provenance question. Add `--offline` to use the same two verified files without network access. An occupied output directory or wrong digest stops the command.

The incoming ID is 5783806464. The suffix is 925152768, 35034587136, 20146611520, 388282880. Zero-based rank 7 costs four misses and each other rank costs three. An automated cold test spent 0.63 s downloading and replaying after environment installation (6.26 s for wheels on that machine). Network speed and installation costs vary. For a dependency error, use the pinned interpreter and run `.venv/bin/python -m pip check`. For a missing offline file, fetch the pinned inputs online first. After an interrupted run, use a fresh output directory. Keep digest verification enabled.

[Generate all 496 pairs for this real decision](example-pairs.md). [Reconstruct retained labels](label-reconstruction.md) from the earliest supported inputs for each family.

### Choose the calculation

    .venv/bin/python reader.py guarded-refit --cache public-cache --out guarded-results
    .venv/bin/python reader.py arithmetic --cells guarded-results/refitted/replay/joint-cells.csv --out counts-results

The first command verifies all 168 candidate partitions, selects the training and validation tickets, fits three horizon-specific models and scores every guarded cell using those new fits. It also derives the marked laws and runs the S2 enclosure, S3 one-sided inversion ceiling and an independent bisection check. It writes new fitted vectors under `guarded-results/fit-run/refit/`. Neither published distribution bundles fitted vectors. For a disconnected test, stage the verified public cache separately and add `--offline`. Both wrappers default to the cache path `public-cache` under the working directory. For reader.py use a new or empty output directory. For reproduce.py use a new output path.

After the first command finishes, the second command uses its locally generated aggregate table to check margins, ordering probabilities and marked laws. Add `--certificates` to verify weighted coverage from these same counts. The arithmetic route does not establish the provenance of its counts. The guarded joint table is generated locally. To check counts from a separately authorized source, pass its CSV explicitly with `--cells`. The reader verifies input and fit seals, computes scientific outputs, and runs kernel consistency checks. Comparison with independent reference outputs is a separate step. See [claims, costs and expected results](../claim-to-command.md), [training and orientation](../examples/guarded-comparison/README.md), [source-to-segment table](../source-segments.csv), [per-family notices](../THIRD_PARTY_DATA.md) and [software license](../LICENSE).

### Prospective scoring and weighting

For an independent comparison, follow the checkout’s [public source-to-score procedure](../prospective-reader/README.md). It fits both scorers from public training rows and scores the registered windows. For weighting alone, the checkout ships [20 signed-step rows](../prospective-summary/statistics/window-steps.csv) and a [calculator](../prospective-summary/README.md). Count arithmetic begins after scoring.

### Historical replay

The frozen-coefficient interface in [REPRODUCE.md](../REPRODUCE.md) requires the authorized archived model and checks its exact digest. New fits have their own provenance. The archived array-replay command additionally requires restricted per-cell losses and dense ranks. Neither input is distributed. The public-ID pair builder supplies an alternative population. Exact historical S0 selection required a private Wiki ordering sidecar: public ordering left 252,384 unmatched oriented identities on each side, all tied.

In the base Git tree, the two historical scripts [regenerate_pairwise.py](https://github.com/SoroushVahidi/lafc-evict-dataset/blob/29e8c1713c192120f0eca219e522dd0c2298e7e0/analysis/pairwise_provenance_repair_20260913/scripts/regenerate_pairwise.py) and [regenerate_pairwise_v2.py](https://github.com/SoroushVahidi/lafc-evict-dataset/blob/29e8c1713c192120f0eca219e522dd0c2298e7e0/analysis/pairwise_provenance_repair_20260913/scripts/regenerate_pairwise_v2.py) assume v0.1 and the author's former directory layout. Treat them as archival. The extracted reader is self-contained and omits those scripts. Default Hub main describes a legacy release; follow [the five-family pin](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/37173bc96de2a615455bf9713bb90d846156af29) or verify AWS v1.0 objects against that revision's manifest.

### Reconstruct a retained segment

Use the family row in `source-segments.csv` to identify the provider, shard, retained CSV field, identity conversion, generator revision, cache state, horizons and known hashes. The verification command accepts separately held raw and processed files. It checks both hashes and all 50,000 positions. The original Wiki hour, compressed-byte provenance and historical environment remain unresolved. The repository MIT license applies to software. Consult source-specific terms and the derived-data notices before redistributing any extracted or newly generated material.

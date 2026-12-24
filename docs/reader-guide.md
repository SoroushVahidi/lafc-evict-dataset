# Finite-horizon reader

*LAFC-Evict: Structural Limits and Sampling Reliability in Finite-Horizon Eviction Supervision*

[Dataset overview, releases, citation and contact](../README.md). Run commands from the repository or extracted ZIP root.

This proposed reader accompanies the five-family v1.0 release. The GitHub dataset at revision `29e8c1713c192120f0eca219e522dd0c2298e7e0` already provides a synthetic walkthrough, a real Wiki shard loader, split masks and an alternative pair builder. This guide describes the privately tested reader proposal. Its commands are available in this tree.

### Start with one decision

From the extracted ZIP root, run the synthetic check with the standard Python library.

    python3 reader.py smoke

For the real example and guarded comparison, use CPython 3.11.17 on Linux x86-64. Create a fresh environment and install the pinned numerical stack. Certificate verification additionally uses GNU C++17 (tested with GCC 13.3; glibc 2.39).

    python3.11 -m venv .venv
    .venv/bin/python -m pip install --only-binary=:all: -r examples/guarded-coverage/dependency.lock
    .venv/bin/python reader.py example --cache public-cache --out example-results

The example fetches a pinned manifest (28,425 bytes) and one Alibaba Block test shard (1,218,368 bytes). It prints the 32 residents in oldest-first order and their stored and replayed losses. At request 16,448, K=32 and H=4 there are 31 minimizers and 31 unequal-cost pairs. Read `example-results/real-example.json` for the incoming page, four requests, released endpoints, regenerated vector and every strict pair of zero-based ranks. Only uniquely compatible ordered LRU transitions qualify. Raw upstream requests are a separate provenance question. Add `--offline` to use the same two verified files without network access. An occupied output directory or wrong digest stops the command.

### Choose the calculation

    .venv/bin/python reader.py guarded-refit --cache public-cache --out guarded-results
    .venv/bin/python reader.py arithmetic --cells guarded-results/refitted/replay/joint-cells.csv --out counts-results

The first command verifies all 168 candidate partitions, selects the training and validation tickets, fits three horizon-specific models and scores every guarded cell using those new fits. It also derives the marked laws and runs the S2 enclosure, S3 one-sided inversion ceiling and an independent bisection check. The fitted vectors are generated locally and must remain outside a redistributed ZIP. For a disconnected test, stage the verified public cache separately and add `--offline`. Start each operation with an empty output directory.

After the first command finishes, the second command uses its locally generated aggregate table to check margins, ordering probabilities and marked laws. Add `--certificates` to verify weighted coverage from these same counts. The arithmetic route does not establish the provenance of its counts. The code-only distribution omits precomputed benchmark counts. To check counts from a separately authorized source, pass its CSV explicitly with `--cells`. See [claims, costs and expected results](../claim-to-command.md), [training and orientation](../examples/guarded-comparison/README.md), [source-to-segment table](../source-segments.csv), [per-family notices](../THIRD_PARTY_DATA.md) and [software license](../LICENSE).

### Historical and restricted routes

The earlier frozen interface in [REPRODUCE.md](../REPRODUCE.md) requires the authorized archived model and checks its exact digest. New fits have their own provenance. Prospective replay additionally requires restricted per-cell losses and dense ranks. Neither input is distributed. The public-ID pair builder supplies an alternative population. Exact historical S0 selection required a private Wiki ordering sidecar: public ordering left 252,384 unmatched oriented identities on each side, all tied.

In the base Git tree, the two historical scripts [regenerate_pairwise.py](https://github.com/SoroushVahidi/lafc-evict-dataset/blob/29e8c1713c192120f0eca219e522dd0c2298e7e0/analysis/pairwise_provenance_repair_20260913/scripts/regenerate_pairwise.py) and [regenerate_pairwise_v2.py](https://github.com/SoroushVahidi/lafc-evict-dataset/blob/29e8c1713c192120f0eca219e522dd0c2298e7e0/analysis/pairwise_provenance_repair_20260913/scripts/regenerate_pairwise_v2.py) assume v0.1 and the author's former directory layout. Treat them as archival. The extracted reader is self-contained and omits those scripts. Default Hub main describes a legacy release; follow [the five-family pin](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/37173bc96de2a615455bf9713bb90d846156af29) or verify AWS v1.0 objects against that revision's manifest.

### Reconstruct a retained segment

Use the family row in `source-segments.csv` to identify the provider, shard, retained CSV field, identity conversion, generator revision, cache state, horizons and known hashes. The verification command accepts separately held raw and processed files. It checks both hashes and all 50,000 positions. The original Wiki hour, compressed-byte provenance and historical environment remain unresolved. The repository MIT license applies to software. Consult source-specific terms and the derived-data notices before redistributing any extracted or newly generated material.

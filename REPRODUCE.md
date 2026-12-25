# Reproduce the five-family eviction benchmark

Start with the [reader guide](docs/reader-guide.md) for the one-shard example, public guarded refit and local guarded count arithmetic. For prospective results, use the checkout’s [source-to-score workflow](prospective-reader/README.md) or [supplied-count calculator](prospective-summary/README.md). This page documents the older frozen and array-replay interfaces.

## Archived guarded coefficients and coverage

On Linux x86-64 use CPython 3.11.17, a C++17 compiler (tested with GCC 13.3) and the supplied software lock. Prepare an environment once:

    python3.11 -m venv .env
    .env/bin/python -m pip install --only-binary=:all: -r examples/guarded-coverage/dependency.lock

The frozen logistic coefficients require separate authorized access to the archived guarded-comparison model JSON. Its SHA-256 is ab145be49195f887e52b1f4e76a36d4b79e97af8882a532c6def85569f27b7ee. The extraction contains no coefficients. With that file, the complete command is

    .env/bin/python reproduce.py guarded --cache cache --models models.json --out result

For separate acquisition use `.env/bin/python reproduce.py acquire --cache cache`. Transport is anonymous. The manifest is pinned to Hub revision 37173bc96de2a615455bf9713bb90d846156af29. Each of the 168 candidate partitions is checked against that manifest while reading the AWS v1.0/ prefix. The other two data objects are the decision and sampled-pair views. The cached command is identical with `offline` in place of `guarded`. Use a fresh result directory. Allow about 1.1 GiB for candidate objects and several GiB for the environment, query spills and outputs. The two-thread reference run takes minutes on a workstation. Coverage needs IEEE long double with at least 64 significand bits, as described in examples/guarded-coverage/README.md.

The workflow writes the release census, 60 joint-credit cells, the pooled comparison, ordering probabilities, exact-input ledger, finite-sample S2 enclosure, S3 upper bounds and independent bisection check. The comparison covers 468,198 guarded groups across all capacities. An S3 upper bound does not identify its coverage probability. `refit` instead of `offline` reconstructs the matched training inputs and fits three horizon-specific scorers. It does not require frozen coefficients. Compare fitted coefficients with tolerance 1e−6, scales with 1e−12, and validation loss with 1e−8; different library builds need not produce bitwise equality.

## One real decision and an alternative pair builder

    .env/bin/python reproduce.py example --cache cache --out case

In the Alibaba Block test partition (retained key cloudphysics), select the first informative trigger at K=32 and H=4. Read stored losses in oldest-first resident order. Starting from successive released LRU states, reconstruct uniquely compatible hit sequences between full misses, checking the next miss after the horizon. The search never uses losses to select requests. Replay each possible forced eviction and compare its miss count to the stored label. real-example.json exposes the trigger offset, incoming page, ordered residents, suffix, individual loss counts and strict index pairs. Ambiguous endpoint transitions stop this example. Other decisions may admit several suffixes.

The bounded-memory alternative under quickstart/pair_builder.py streams complete resident groups. See quickstart/README.md for its invocation. Selection-assisted reconstruction matched one million transformed historical pairs. Under public ordering, 252,384 oriented Wiki2018 identities per side remained unmatched, all tied. A new deterministic sample answers a different selection question.

## Ticket specification

Use NumPy 1.24.3 PCG64, restarted per horizon and family/capacity with seed 1021 + 800f + K, where f indexes cloudphysics, metacdn, metakv, twemcache, wiki2018 starting at zero. Sort distinct physical triggers by request offset and candidates by ascending released page ID. Intersect historical and guarded chronological training roles, then do the same for validation. In training then validation order, skip an empty stratum; otherwise choose up to 512 or 256 eligible group indices without replacement and sort them. In this order draw 64 attempts per group: draw the entire first-index vector uniformly from [0,K), then the entire offset vector from [1,K). The second index is (first + offset) mod K. Orient each pair by increasing index; retain unequal losses only, with target one if the first resident costs less. Never refill discarded ties. This differs from S6 evaluation, which is uniform over strict pairs.

tickets.json records the group and both oriented-index hashes, the alternate triangular-ticket result and the number of changed attempts. Hash row-major little-endian int64 group indices and unsigned bytes for the two rank vectors. In the worked stratum (seed 1053), the archived left and right hashes begin 6d10b75f and f831efc6. examples/ticket-identities.json gives full hashes. The archived fitting source orders these RNG operations explicitly; agreement with performance estimates was not used to choose them.

## Replay from archived loss and rank arrays

With CPython 3.12.3 and examples/prospective/requirements.lock, run `python reproduce.py prospective --authorized-inputs INPUT --out prospective-result`. This mode requires a separately authorized index with 20 window/capacity cells and aligned loss and dense-rank arrays, described in examples/prospective/README.md. They are absent from the public release. It replays stored losses and scores into 240 exact rows, 120 probability rows and family-weighted summaries. Computing a gap from published bins verifies arithmetic alone. Production of the original labels, scores and windows is upstream.

## Lineage and migration

The public generator revision is e9ac132c0aba12c640b0663af8c8bb6c946e81e1 in SoroushVahidi/Augmented-caching. The synthetic replay carries its function fingerprint and notice in quickstart/. The five-family v1.0 repackaging uses scripts/build_v1_five_family_release.py in the dataset checkout. The release stores finite-horizon forced-victim losses, historical hash splits and public identifiers. The guarded replay uses horizons 4, 8 and 16, capacities 32 through 256, and a common 16-request guard on 30k/40k/50k boundaries. Later optimized labelers do not establish historical generator identity.

Use the reader guide for public v1.0 workflows. The tiny CSV baseline in examples/load_and_evaluate_baseline.py and older export, decision-view and pair-view scripts retain their historical layouts and dependencies. They are preserved in the pinned repository. The frozen coefficient and prospective input files require rights review. Observe LICENSE, THIRD_PARTY_DATA.md, the generator notice and each upstream family's terms before reuse.

| Claim | Entry point | Evidence available to a reader |
|---|---|---|
| Synthetic mechanics and ties | smoke | Included synthetic rows |
| Released real decision | example | Public candidate partitions; labels and independent replay are reported separately |
| Guarded counts, frozen comparison and coverage | guarded or offline | Public v1.0 partitions plus separately authorized parameters |
| Matched training inputs and refit | refit | Public v1.0 partitions and pinned environment |
| Archived prospective array replay | prospective | Separately authorized loss and rank arrays |
| Alternative pair selection | quickstart/pair_builder.py | Complete sorted group CSV; exact historical reselection remains unavailable |

The standalone extraction is the runnable subset of the pinned repository. Start with the linked reader guide; historical paths in the repository README resolve in the full checkout. The non-Wiki example writes a strict pair list for one decision only. The release census streams histograms and never constructs all resident pairs.

Three historical scripts in analysis/sigmod_target_discriminativeness_20260913/scripts/ (01_decision_view_analysis.py, 02_candidate_level_analysis.py and 03_pairwise_analysis.py) assume the older v0.1 layout. Use the census and guarded comparison above for v1.0. The historical regenerate_pairwise_v2.py also relies on historical inputs; use the documented streaming builder for a newly selected sample. The [generator entry point](https://github.com/SoroushVahidi/Augmented-caching/blob/e9ac132c0aba12c640b0663af8c8bb6c946e81e1/scripts/build_evict_value_dataset_wulver_v1.py) in the separate generator repository consumes a trace manifest and WulverDatasetConfig; public candidate rows are downstream of that step.

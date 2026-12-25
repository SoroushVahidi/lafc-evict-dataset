# Reproducing the five-family benchmark

Start at the [reader guide](docs/reader-guide.md) for setup and one real eviction decision. Use CPython 3.11.17 on Linux x86-64 and the guide’s `.venv` for all `reproduce.py` commands below except archived prospective replay. Both wrappers default to `public-cache`. Run from the root with Python assertions enabled.

| Question | Input and workflow | Output |
|---|---|---|
| How many unequal-cost pairs occur? | [Public candidate census](#public-candidate-census) | Strict pairs across all five released streams |
| What does refitting recover? | [Guarded refit](docs/reader-guide.md#choose-the-calculation) | New fits, 60 joint tables, ordering and coverage certificates |
| How do the scorers rank on new windows? | Checkout: [fit logistic and histogram boosting from public inputs](prospective-reader/README.md) | 20 cells and 240 comparison rows |
| How does weighting change the result? | Checkout: [calculate from supplied signed-step counts](prospective-summary/README.md) | 120 probability rows and two weighted gaps |
| What did frozen parameters or archived ranks produce? | [Frozen guarded replay](#frozen-guarded-replay) or [archived arrays](examples/prospective/README.md) | Requires additional historical inputs |

## Public candidate census

    .venv/bin/python reproduce.py acquire --cache public-cache
    mkdir census-results
    .venv/bin/python examples/release_example.py public-cache census-results offline

Acquisition verifies the pinned checksum manifest and all 168 candidate partitions (about 1.1 GiB). Preserve their relative paths. The manifest lists 170 Parquet objects; the decision and sampled-pair views are unnecessary here. The kernel reads the verified cache, checks a real example and training tickets, and writes census.json. It expects an existing empty destination. It does not independently rehash all candidate bytes: run acquire first. Expected census: 277,995,072 rows and 199,270,257 unequal-cost pairs. No coefficient file is required.

## Fitting only

    .venv/bin/python reproduce.py refit --cache public-cache --out fit-only

Stage the candidate cache with acquire first. Choose a nonexistent output path. This command builds matched tickets, selects and writes fits; it does not score the guarded test frame with them. For the complete route use reader.py guarded-refit, which checks the fit seal, scores with the new parameters and runs the certificates. Ticket rules are specified below.

## Frozen guarded replay

    .venv/bin/python reproduce.py offline --cache public-cache --models /path/to/authorized/models.json --out frozen-results

The offline wrapper requires the verified cache and an independently obtained archived coefficient file with SHA-256 ab145be49195f887e52b1f4e76a36d4b79e97af8882a532c6def85569f27b7ee. The online `guarded` mode can fetch missing candidate files and enforces the same model hash. Both perform a census, score the frozen model and run the coverage kernels. New fits have different provenance. The prior private comparison used tolerances of 1e−6 for slopes, 1e−12 for scales and 1e−8 for validation loss. Public scoring does not have the archived vector and makes no byte-identity test against it.

## Decision view and evaluation masks

The decision view is a separate Parquet object. Candidate acquisition does not fetch it. From the root, use a fresh path and verify the pinned release checksum before decoding. These mask utilities need NumPy, pandas and PyArrow. The numerical reader environment is separate and does not install pandas.

```sh
python3.12 -m venv .masks
.masks/bin/python -m pip install numpy pandas pyarrow
mkdir -p public-cache/data/decision_view
view=public-cache/data/decision_view/decision_view.parquet
curl -fL 'https://huggingface.co/datasets/SoroushVahidi/lafc-evict/resolve/37173bc96de2a615455bf9713bb90d846156af29/data/decision_view/decision_view.parquet' -o "$view" &&
echo "47d7a5ec5b7a32152d907f004ffb33def1fe4ef9e08bd9aa74d24eceba0a2e07  $view" | sha256sum -c - &&
.masks/bin/python quickstart/splits.py "$view" evaluation-masks-v1
```

The output path must be absent. Masks identify split membership and horizon crossings using request indices. See the [mask definitions](quickstart/README.md#evaluation-masks).

## Ticket specification

Use NumPy 1.24.3 PCG64, restarted per horizon and family/capacity with seed 1021 + 800f + K, where f indexes cloudphysics, metacdn, metakv, twemcache, wiki2018 starting at zero. Sort distinct physical triggers by request offset and candidates by ascending released page ID. Intersect historical and guarded chronological training roles, then do the same for validation. In training then validation order, skip an empty stratum; otherwise choose up to 512 or 256 eligible group indices without replacement and sort them. In this order draw 64 attempts per group: draw the entire first-index vector uniformly from [0,K), then the entire offset vector from [1,K). The second index is (first + offset) mod K. Orient each pair by increasing index; retain unequal losses only, with target one if the first resident costs less. Keep duplicate tickets. Never refill discarded ties. The common guard requires t+16 strictly before the relevant 30,000 or 40,000 boundary. This differs from S6 evaluation, which is uniform over strict pairs.

tickets.json records the group and both oriented-index hashes, the alternate triangular-ticket result and the number of changed attempts. Hash row-major little-endian int64 group indices and unsigned bytes for the two rank vectors. In the worked stratum (seed 1053), the archived left and right hashes begin 6d10b75f and f831efc6. [Ticket identities](examples/ticket-identities.json) gives full hashes; the archived order retains 98 strict training tickets versus 95 with triangular enumeration. The real decision’s 31 strict pairs count a different population. The archived fitting source orders these RNG operations explicitly; agreement with performance estimates was not used to choose them.

## Archived prospective replay

Use a separate CPython 3.12 environment (tested at 3.12.3). This wrapper checks Python 3.12, NumPy 2.3.5, SciPy 1.17.1 and the authorized index digest. Use an absent output path.

    python3.12 -m venv .array-env
    .array-env/bin/python -m pip install -r examples/prospective/requirements.lock
    .array-env/bin/python reproduce.py prospective --authorized-inputs /path/to/arrays --out array-results

For the direct resumable engine, see the [archived array schema](examples/prospective/README.md). This interface replays supplied losses and ranks. The [checkout’s independent scoring workflow](prospective-reader/README.md) instead obtains requests and trains both scorers.

## Lineage and migration

The public generator revision is e9ac132c0aba12c640b0663af8c8bb6c946e81e1 in SoroushVahidi/Augmented-caching. The synthetic replay carries its function fingerprint and notice in quickstart/. The five-family v1.0 repackaging uses scripts/build_v1_five_family_release.py in the dataset checkout. The release stores finite-horizon forced-victim losses, historical hash splits and public identifiers. The guarded replay uses horizons 4, 8 and 16, capacities 32 through 256, and a common 16-request guard on 30k/40k/50k boundaries. Later optimized labelers do not establish historical generator identity.

Use the reader guide for public v1.0 workflows. The tiny CSV baseline in examples/load_and_evaluate_baseline.py and older export, decision-view and pair-view scripts retain their historical layouts and dependencies. They are preserved in the pinned repository. Archived coefficients and archived rank/loss arrays require separate access. Observe LICENSE, THIRD_PARTY_DATA.md, the generator notice and each upstream family's terms before reuse.

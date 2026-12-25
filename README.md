# LAFC-Evict

At a full-cache miss, which resident would cost the fewest misses to evict? LAFC-Evict records the result of forcing each possible victim, admitting the incoming page and replaying the same subsequent requests under LRU. A small loss is good. Several residents can attain the same minimum.

From this repository, run **`make -C quickstart smoke`** with Python 3.12. Expect one strict pair and one scorer disagreement. This offline check uses two synthetic decisions. The [quickstart](quickstart/README.md) also includes a checked loader for one 288 KB released partition, an executable notebook and a streaming pair builder.

Use the **repository checkout** for [prospective scoring from public request windows](prospective-reader/README.md), [arithmetic from supplied prospective counts](prospective-summary/README.md), the [496-pair export](docs/example-pairs.md) and [source reconstruction](docs/label-reconstruction.md). Use either the checkout or the **standalone reader ZIP** for smoke, the one-shard Alibaba example, guarded refitting and arithmetic on locally generated guarded counts.

For a real decision, follow the [reader guide](docs/reader-guide.md) or select the standalone reader asset on the [releases page](https://github.com/SoroushVahidi/lafc-evict-dataset/releases). The example needs two files totaling 1,246,793 bytes. The five-family **dataset v1.0** is a separate version. It accompanies *LAFC-Evict: Structural Limits and Sampling Reliability in Finite-Horizon Eviction Supervision*.

| Version | Contents | Download |
|---|---|---|
| v1.0 | Five processed streams. 277,995,072 candidate rows, 2,363,286 decision-horizon groups and one million sampled pairs. | [Immutable Hub revision](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/37173bc96de2a615455bf9713bb90d846156af29) or `s3://lafc-evict-open-data/v1.0/` via the [AWS registry](https://registry.opendata.aws/lafc-evict/) |
| v1.1 | Five-family views plus a separate 60-row BrightKite aggregate. | [Hub v1.1](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/v1.1) |
| v0.3 | Legacy Wiki2018-only distribution. | [Hub main](https://huggingface.co/datasets/SoroushVahidi/lafc-evict/tree/main) or the historical AWS bucket root |
| v0.2 | Archival preview. | [Zenodo record 21895844](https://zenodo.org/records/21895844) |

Cite the five-family [benchmark preprint, SSRN 7625523](https://ssrn.com/abstract=7625523), the release revision and the relevant source notices. The [earlier method preprint, SSRN 6636732](https://ssrn.com/abstract=6636732) and the published method article in [Knowledge-Based Systems 356 (2027), 117353](https://doi.org/10.1016/j.knosys.2026.117353) describe the eviction-value approach. The method implementation lives in [Augmented-caching](https://github.com/SoroushVahidi/Augmented-caching).

## Read the views

| View | Unit and key | Interpretation |
|---|---|---|
| `data/candidate_rows/` | One resident per decision and horizon. Add `candidate_page_id` to the group key. | `y_loss` counts subsequent misses for that eviction. The oldest resident has recency rank zero. |
| `data/decision_view/decision_view.parquet` | Source segment (`trace_name`, `dataset_source`, `trace_family`), capacity, request position `decision_t` and horizon. | The minimum loss, optimal residents and regret summarize the complete group. One physical decision can appear at three horizons. |
| `data/pairwise_sample/pairwise_sample.parquet` | Two oriented residents of a decision-horizon group. | The three labels encode A better, B better or tied. This shipped sample omits many possible pairs. |

The release uses actual request indices. Nearby decisions can share future requests, and nested horizons reuse the same residents. See [split definitions and mask commands](quickstart/README.md#evaluation-masks) before using loss as a training target.

## Provenance and uses

The historical generator replayed ordered cache states on retained processed streams and labeled forced-victim continuations. The v1.0 exporter packaged those views and pseudonymized Wiki identifiers. Later labelers provide additional implementations. Agreement on synthetic examples checks behavior on those examples; it cannot identify which program originally produced a release.

The retained key `cloudphysics` means Alibaba Block. Its processed request file has SHA-256 `fedb3d31ee3c1dd847d25f967392cdf0fdec1e9c1fbb6808772e281bc8d4fb57`. This identifies processed bytes. Several upstream retrieval commands, original bytes and the exact historical environment remain unresolved.

After the documented identifier transform, all one million oriented pair rows agree with the distributed table (60,673 A better, 61,065 B better, 878,262 tied). Reconstructing with public ordering alone left 252,384 unmatched oriented Wiki identities in each direction, all tied. A reconstruction using recorded selection positions and orientations is selection-assisted. A checksum can verify file identity; it cannot supply the missing selection recipe.

| Check | Command (from the repository root) | Expected result |
|---|---|---|
| Synthetic comparison and replay | `make -C quickstart smoke` | One strict disagreement; 4,224 synthetic replay comparisons |
| Pinned file and decoder | `python3 quickstart/load_partition.py` | 131,072 Wiki validation rows |
| Pair enumeration | `python3 quickstart/pair_builder.py --input quickstart/synthetic.csv --strict --out pairs.csv` | One strict pair |
| Release masks | `python3 quickstart/splits.py decision_view.parquet evaluation-masks-v1` | Two separate mask directories plus denominators |
| Historical evidence | [Analysis index](analysis/README.md) | Frozen tables with their original scope |

## Source terms

The release documents CC BY 4.0 for [Alibaba Block](https://github.com/alibaba/block-traces) and [Twemcache](https://github.com/twitter/cache-trace), Apache-2.0 for [MetaKV and MetaCDN](https://cachelib.org/docs/Cache_Library_User_Guides/Cachebench_FB_HW_eval/), and CC0 for the [Wiki2018 pageview source](https://dumps.wikimedia.org/other/pageviews/). Wiki requests form a pageview-derived proxy. Consult [third-party notices](THIRD_PARTY_DATA.md), the [source registry](manifests/source_family_registry.yaml) and the [MIT license for repository code](LICENSE). The code license applies to software; each source retains its own data terms.

## Historical material

The [archived article PDF](paper/performance_evaluation/LAFC-Evict-Performance-Evaluation.pdf), its [historical state record](docs/PERFORMANCE_EVALUATION_FINAL_SUBMISSION_STATE.md), and the earlier conference development tree retain their original paths. See the [release verification guide](docs/RELEASE_REVISION_VERIFICATION.md), [workflow history](dataset_card/REPRODUCE.md), [release status](docs/LAFC_EVICT_PUBLICATION_STATE.md) and [tutorial](https://github.com/SoroushVahidi/lafc-evict-tutorial) for related material.

## Acknowledgments / Support

The project acknowledges research-computing, API, and data-hosting support disclosed in the manuscript, including Google Cloud Research Credits, Cohere Labs Catalyst, CloudRift AI Builder, AWS Open Data Sponsorship, and NJIT Wulver high-performance computing resources.

## Contact

Soroush Vahidi
New Jersey Institute of Technology
sv96@njit.edu

# Claims, inputs and expected results

Run commands from the distribution root after the [reader setup](docs/reader-guide.md). A decision is a full-cache miss. A group fixes the decision, capacity and horizon. A strict pair consists of two residents with unequal forced-eviction losses. Recovery measures how often a sample gives the reference scorer ordering on a fixed population.

| Question | Command or procedure | Reference observation and cost |
|---|---|---|
| Does the evaluator handle ties? | `python3.12 reader.py smoke` | Two synthetic decisions, one strict pair and one scorer disagreement. Checks 4,224 forced-victim outcomes and executes the notebook code cells. Standard library, no download. |
| What happened at one actual decision? | `.venv/bin/python reader.py example --cache public-cache --out case` | Alibaba Block, K=32, H=4, t=16448. Replays 32 losses, finds 31 minimizers and 31 strict pairs. Pinned manifest and shard total 1,246,793 bytes. |
| How many pairs are unequal across the release? | [Verify the public cache and run the census kernel](REPRODUCE.md#public-candidate-census) | 199,270,257 strict of 24,791,643,360 pairs and 277,995,072 rows. All 168 candidate partitions, about 1.1 GiB. |
| Can refitting recover the guarded comparison? | `.venv/bin/python reader.py guarded-refit --cache public-cache --out guarded-results` | Fits new models using [training tickets](REPRODUCE.md#ticket-specification), scores 60 cells and runs certificates. Allow several GiB beyond the cache. One automated online run took 401.78 s after setup. |
| Can counts alone reproduce the probabilities? | `.venv/bin/python reader.py arithmetic --cells guarded-results/refitted/replay/joint-cells.csv --out sums` | Uses a locally generated 60-row table. Add `--certificates` and choose a new destination for a separate certificate check. No data fetch. |
| Can the published pair view be supplemented? | Checkout: [export an entire group](docs/example-pairs.md) | 496 pairs, including 465 ties, for the one decision. Time grows quadratically with resident count. |
| Can the retained inputs be reconstructed? | Checkout: [source-to-label procedures](docs/label-reconstruction.md) | Provider objects, transformations, checksums and ordered comparisons. Historical attribution gaps remain for Twemcache and Wiki. |
| Does the prospective sign transfer? | Checkout: [fit and score public requests](prospective-reader/README.md) | Train logistic and histogram boosting, score 20 cells, then aggregate 240 exact rows. Linux x86-64, libzstd, two pinned environments, NUMBA_OPT=0; allow at least 8 GiB beyond the candidate cache. The reference producer recorded about 148 s after staging. |
| Can the same window weights be checked without scoring? | Checkout: [run the supplied-count calculator](prospective-summary/README.md) | 20 signed-step rows yield 120 probability rows. Three disjoint Twemcache windows share one sampled source. |
| Can archived inputs be replayed? | [Frozen model](REPRODUCE.md#frozen-guarded-replay) or [loss and rank arrays](examples/prospective/README.md) | Requires separately authorized inputs. |

### Guarded reference values

At 1,000 attempts, recovery of logistic over recency was 18.1716768% under S1 (uniform pair) and 99.5797739% under S6 (uniform strict pair). The public-row refit gave 468,198 groups across all capacities and a net credit difference of 645,720 over 39,145,890 strict pairs. At 10,000 attempts the S2 coverage enclosure was [0.803931022202485879, 0.803932335658759680]; the S3 inversion ceiling was 0.925603958322913728. See the [scientific reader revision](https://github.com/SoroushVahidi/lafc-evict-dataset/tree/92576595446c5d252fd586b7b0dcff13e5be2d7d) and [coverage calculation](examples/guarded-coverage/README.md).

The reader automatically verifies public files, fit-output seals, cell margins, the normalized marked laws and the S3 bisection check. The automated anonymous refit using the [published guarded implementation](https://github.com/SoroushVahidi/lafc-evict-dataset/tree/00e6e925268e2c7b7da93bc5e0b3e46fea314b9f) supplied sealed outputs to a separate verifier. That comparison checked all 60 nine-bin tables, probabilities and unrounded bounds. A private coefficient comparison met numerical tolerances despite byte differences. A reader needs no archived coefficients to refit or to compare the published scientific values. Exact agreement in one pinned environment does not establish agreement for other library builds.

### Recalculate the weighting from the printed tables (checkout)

Take strict counts from Supplement Table S3 and the logistic-minus-recency **L/R** rows of the **Gap (pp)** column in Table S4. Use one family name for all three TW windows. Wiki-1 supplies no strict pairs and its gap is undefined. From the checkout root:

```sh
cat > windows.csv <<'CSV'
family,window,strict,gap_pp
MetaKV,KV-1,1263140,-1.052
Twemcache,TW-31,5300545,0.925
Twemcache,TW-5,4857386,1.006
Twemcache,TW-8,5207264,0.394
Wiki,Wiki-1,0,
CSV
python3.12 reader_support/window_weights.py windows.csv
```

Expect +0.6322 pp pooled and −0.1385 pp equal-family using printed inputs. Pooling weights each window by its strict count. Equal-family weighting first averages windows within each informative family, then averages the two family means. The exact integer summaries yield +0.6321 and −0.1384 pp.

### Scope of secondary evidence

Theorem 1 and Supplementary Section S3 give the structural characterization. The synthetic examples exercise particular suffixes. The paper’s matched next-use comparison uses labels on identical states; Section 2 reports 278 opposed pairs among 12,104,020 jointly strict pairs. Supplement Table S1 reports repeated-sampling bias, RMSE, interval availability, conditional coverage and width. The public reader evaluates finite-frame laws and bounds. It has no one-command recreation of those calibration repetitions, the matched next-use study, the complete policy factorial, the historical bootstrap, deployed-selector experiments or timings. The [archival analysis index](analysis/README.md) describes earlier analyses and their populations.

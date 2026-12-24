# Enumerate a real decision

From the repository root, complete the [one-shard example](reader-guide.md) first. In the same pinned environment, export this decision for the existing public pair iterator. The export reads just the verified shard. The group CSV keeps the published identities and scores.

```sh
.venv/bin/python - <<'PY'
from pathlib import Path
import csv
import pyarrow.parquet as pq
from reader import KEY, inputs
cache = Path("public-cache")
inputs(cache, example=True, offline=True)
columns = ["trace_family", "capacity", "decision_id", "horizon", "candidate_page_id",
           "candidate_recency_rank", "recent_candidate_request_rate", "y_loss"]
table = pq.ParquetFile(cache / KEY).read(columns=["decision_t", *columns])
rows = [r for r in table.to_pylist() if r.pop("decision_t") == 16448]
rows.sort(key=lambda r: int(r["candidate_recency_rank"]))
if [r["candidate_recency_rank"] for r in rows] != list(range(32)):
    raise ValueError("Incomplete or duplicated resident ranks")
with open("example-group.csv", "x", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
PY
python3 quickstart/pair_builder.py --input example-group.csv --out all-pairs.csv
python3 quickstart/pair_builder.py --input example-group.csv --strict --out strict-pairs.csv
```

Each line orients the smaller recency rank as A and the larger as B. Equal losses are ties. Lower loss is better. For this state the files have 496 and 31 data rows respectively, leaving 465 ties. The iterator visits K(K−1)/2 comparisons with O(K) resident storage. Write only the groups you need. A permutation of the group changes orientations. Here rank order is explicit.

For a reproducible alternative sample, run `PYTHONPATH=quickstart python3 -c "from mini import sample; print(sample('example-group.csv','S1',64,7))"`. This takes 64 draws with replacement from all pairs, using seed 7. S6 samples strict pairs instead. Preserve the input order and seed. Exact historical S0 Wiki identities require selection positions and orientations from an unreleased sidecar. Public ordering leaves 252,384 unmatched tied identities on each side. The new sample does not recover them.

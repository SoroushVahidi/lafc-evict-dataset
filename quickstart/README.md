# Evaluate two eviction choices

Run `make smoke` here with Python 3.12. The synthetic example has two decisions. One pair has unequal costs and the other ties. LRU regret averages 0.5 subsequent misses per decision. Choosing either resident with equal probability gives 0.25. A separate synthetic replay checks 4,224 forced-victim outcomes against the reference implementation. Only misses after the incoming request count.

Run `make notebook` to execute the same functions from the notebook. To construct only unequal-cost pairs from a sorted candidate CSV, run `python3 pair_builder.py --input synthetic.csv --strict --out pairs.csv`. The builder holds one decision-horizon group at a time. Resident rows must be contiguous and groups sorted lexicographically by family, capacity, decision ID and horizon as strings.

## Real released rows

With PyArrow installed, `python3 load_partition.py` reads one fixed 288,275-byte Wiki validation shard at the pinned five-family revision, verifies its SHA-256 and decodes 131,072 rows. Supply `--input FILE` for a local copy of that object. This partition illustrates loading only.

## Evaluation masks

From the repository or ZIP root, follow [decision-view acquisition and mask setup](../REPRODUCE.md#decision-view-and-evaluation-masks). The mask script reads data/decision_view/decision_view.parquet under the chosen local cache. Use a new output path. The two versioned mask directories join on trace name, dataset source, family, capacity, decision request index and horizon. Each processed stream contains exactly 50,000 requests. Do not use adjacent decision rows as successive requests.

The chronological roles use request boundaries 30,000 and 40,000. All three horizons use the same strict guard: the trigger index plus 16 must be less than the role end (30,000, 40,000 or 50,000). These are the matched-policy and chronological calibration partition rules. Their fitted scorers, eligible comparisons and outcomes remain separate.

Historical release roles instead hash the trace name and 4,096-request chunk using seed 7. The utility verifies assigned roles against the released split column. It checks each actual future suffix from t+1 through min(t+H,49999). One mask excludes crossing groups. A conservative mask excludes every horizon of a decision with any crossing. Neither changes the released assignments. Denominators are written by family, capacity, horizon and role. Both masks preserve shared causal history and within-role dependence. Filtering saved predictions cannot remove exposure during training. Estimating that sensitivity would require new fits.

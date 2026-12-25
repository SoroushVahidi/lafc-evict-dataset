# Exact prospective window arithmetic

This optional table contains 20 rows, one per registered window and scorer contrast, summed over four capacities and three horizons. It contains no resident identities, event-level ranks, raw requests or fitted model parameters. Its SHA-256 is bd6cce821cf9b0f687c2a57f0f7873d53722f4afd228e5a215fb79bddae77b7f.

From the repository root use the tested CPython 3.12.3 environment. The output directory must be new:

```sh
cd prospective-summary
python3.12 -m venv .calc
.calc/bin/python -m pip install -r requirements.txt
.calc/bin/python code/aggregate.py statistics/window-steps.csv results
```

The key is (window, family, contrast). physical counts distinct full misses across capacities; groups counts their three horizons. pairs counts all unordered pair opportunities and strict counts unequal-cost opportunities. Columns m2, m1, zero, p1, p2 count strict pairs by their signed difference of twice-credits. Their sum equals strict. Prediction ties contribute half credit. A positive contrast favors the first scorer. S1 uses the all-pair population, accounts for empty strict samples and S6 draws conditionally on strict pairs. The supplied integers reproduce the 120 window/design/budget rows and the rational pooled and equal-family margins. Window pooling weights strict pairs; the alternative averages windows within each informative family and then the families equally. Three windows share the same Twitter object. Wiki has four undefined contrasts.

The integer table supports exact population arithmetic and numerical evaluation of the specified probability law. It does not preserve the 240 cell-specific nine-bin tables and cannot reconstruct losses, ranks or original trace provenance. See notices/ for sources, transformations and applicable notices. The [prospective reader](../prospective-reader/README.md) regenerates the counts from request streams.

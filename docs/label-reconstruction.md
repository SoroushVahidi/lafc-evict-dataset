# Reconstruct a label from retained requests

[Five-family inputs, hashes and test keys](source-to-label.csv) · [Source terms](../THIRD_PARTY_DATA.md) · [Reader guide](reader-guide.md).

Start with the retained file whose **whole-file** SHA-256 matches the family row. For the first three rows below, the first 6 MiB of the named public compressed object sufficed to reconstruct that file. These are byte-zero **prefix** hashes. The source table gives both the header transformation and the number of data lines; preserve all other bytes and ordering. For Twemcache and Wiki2018, this route starts at a separately held June head. The tested Wikimedia hour reproduces an April head and disagrees with June at 49,999 of 50,000 positions. Twemcache supplied zero comparison bytes.

| Family | Prefix SHA-256 | Object |
|---|---|---|
| cloudphysics | `e24c53481fc1f2936420cf13d90d3000d57d00579109ae10ca81629fdb61f006` | [compressed source](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2020_alibabaBlock/alibabaBlock2020.csv.zst) |
| metacdn | `80c3662a476c1e3df4a10d006c8622595f987b23445ae19711b72ae8344f4ee2` | [compressed source](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2023_metaCDN/reag0c01_20230315_20230322_0.2000.csv.zst) |
| metakv | `a5bd0878d700ac692bb3f207569ee9205e955e2e8da4a3a77d8fbf168f0eff68` | [compressed source](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2022_metaKV/kvcache_202206/kvcache_traces_1.csv.zst) |

For a confirmed prefix, use the URL and digest above and the retained basename in the CSV. Set URL and PREFIX_SHA256 from the prefix table, F to its family key and HEAD to its retained basename. These commands require curl, libzstd and Python. From a fresh reader checkout:

```sh
curl --fail --location --range 0-6291455 --max-filesize 6291456 "$URL" -o prefix.zst
printf '%s  prefix.zst\n' "$PREFIX_SHA256" | sha256sum -c -
python3 reader_support/recover_head.py "$F" prefix.zst --write-head "$HEAD"
```

Clone [Augmented-caching](https://github.com/SoroushVahidi/Augmented-caching) and check out `e9ac132c0aba12c640b0663af8c8bb6c946e81e1`. Set F to the family key, install its dependencies and work from that checkout. Put the verified head at `data/raw/$F/$HEAD` where HEAD is a basename. Non-Wiki parsers read the single-file manifest below. For Wiki place only the June CSV in its directory. Each row emits one unit-cost object in retained order. Preserve duplicates.

```sh
if [ "$F" != wiki2018 ]; then
  python3 -c 'import json,sys,pathlib; p=pathlib.Path(sys.argv[1]); (p.parent/"manifest.json").write_text(json.dumps({"files":[p.name]})+"\n")' "data/raw/$F/$HEAD"
fi
PYTHONPATH=src python3 scripts/datasets/prepare_dataset.py --dataset "$F" --raw-dir data/raw --output-dir data/processed --format jsonl --limit 50000
python3 "$READER/reader_support/check_segment.py" "$F" "data/raw/$F/$HEAD" "data/processed/$F/trace.jsonl"
```

READER is the absolute path to the reader checkout. Repeat for each available head. The original seven-row manifest includes two other families. To reconstruct the five release streams, keep only the listed five, preserving the original names and source fields:

```sh
awk -F, 'NR==1 || $4 ~ /^(cloudphysics|metacdn|metakv|twemcache|wiki2018)\r?$/' analysis/wulver_trace_manifest_full.csv > five.csv
PYTHONPATH=src python3 scripts/build_evict_value_dataset_wulver_v1.py --trace-manifest five.csv --capacities 32,64,128,256 --horizons 4,8,16 --split-mode trace_chunk --chunk-size 4096 --split-seed 7 --history-window 64 --max-requests-per-trace 50000 --max-rows-per-shard 500000 --out-dir reconstructed
```

Each cache starts empty. On a full miss, force each victim once, insert the trigger as newest, then count LRU misses over the next min(H, 49999−t) requests. The trigger is excluded. Compare ordered residents and all integer losses at the family test keys after the release identifier transform for Wiki. Use the release builder in the dataset checkout for Parquet packaging. The helper and original generator are distinct. The current software and this configuration document a reconstruction. Seven source fingerprints and archived sample replay corroborate it; 250,000 identities and 97,920 losses at 272 states were checked. The 40-state diagnostic overlaps those events. The original June environment, intermediate files and two upstream acquisition records are incomplete. No full five-family regeneration is claimed.

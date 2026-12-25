# Cluster26 request-key windows, version 1

These three gzip files contain ordered JSON arrays of anonymized keys from Twitter’s March 2020 Twemcache trace. Twitter provides the trace under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The upstream license text accompanies these files. Credit Twitter and Juncheng Yang, Yao Yue and K. V. Rashmi, “A large scale analysis of hundreds of in-memory cache clusters at Twitter” (OSDI 2020). CMU PDL hosts the sorted sample100 derivative. This adaptation is by Soroush Vahidi for LAFC-Evict. The providers do not endorse it. [Provider and original documentation](https://github.com/twitter/cache-trace) · [Study](https://www.usenix.org/conference/osdi20/presentation/yang) · [CMU source directory](https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/open_source/sample100/)

All three blocks come from one retained `cluster26.sort.sample100.zst` object, SHA-256 `79384e238de23d38ac7c73a1c689dc694721f271101bf1e6f0edc1c160acc9c7`. Read the headerless seven-column CSV in order, strip column two, and retain each nonempty key including repeats. Select zero-based half-open ranges after this projection. Serialize the keys as a compact UTF-8 JSON string array without a final newline. Compress with gzip level 9, empty filename and timestamp zero.

| Block | Start inclusive | End exclusive | Requests |
|---|---:|---:|---:|
| 5 | 250000 | 300000 | 50000 |
| 8 | 400000 | 450000 | 50000 |
| 31 | 1550000 | 1600000 | 50000 |

The [manifest](../../metadata/twemcache-v1.json) records file names, sizes and SHA-256 digests for compressed and ordered bytes. From the prospective-reader directory run `python3 code/test_subset.py`. With the original object, `python3 code/windows.py project twemcache-5-520b74c8 cluster26.sort.sample100.zst block5.json` reproduces the uncompressed block. Use the other registered window names analogously. These are prospective windows. The original June acquisition remains unresolved.

"""Verify source bytes and project a specified 50,000-request block in retained order."""
import argparse
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
from urllib.request import Request, urlopen
from prefix import chunks, lines, projection

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "metadata/sources.json").read_text())
WINDOWS = {r["window"]: r for r in json.loads((ROOT / "metadata/windows.json").read_text())}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def fetch(family, path):
    source = SOURCES[family]
    limit = source["bytes"]
    request = Request(source["url"], headers={"Range": f"bytes=0-{limit-1}", "Accept-Encoding": "identity"})
    with urlopen(request, timeout=12) as response:
        if response.status == 206 and not response.headers.get("Content-Range","").startswith(f"bytes 0-{limit-1}/"):
            raise ValueError("Unexpected partial response")
        if response.status != 206 and not (response.status == 200 and source["scope"].startswith("complete")):
            raise ValueError("Expected an explicit range response")
        data = response.read(limit + 1)
    if len(data) != limit or hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ValueError("Source size or digest mismatch")
    with path.open("xb") as f:
        f.write(data)

def records(family, stream, held):
    if held and family != "twemcache":
        field = "key" if family == "metakv" else "object_id"
        for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8", newline="")):
            if key := row[field].strip():
                yield key
    elif family == "wiki2018":
        for row in csv.DictReader(line.decode("utf-8") for line in projection(family, stream)):
            yield row["object_id"].strip()
    else:
        decoded = (line.decode("utf-8") for line in lines(chunks(stream, False)))
        if family == "metakv":
            for row in csv.DictReader(decoded):
                if key := row["key"].strip():
                    yield key
        else:
            for row in csv.reader(decoded):
                if len(row) != 7:
                    raise ValueError("Expected seven Twitter trace columns")
                if key := row[1].strip():
                    yield key

def project(window, source, dest):
    r = WINDOWS[window]
    family = r["family"]
    digest = sha(source)
    meta = SOURCES[family]
    if digest not in (meta["sha256"], meta["held_sha256"]):
        raise ValueError("Unrecognized source digest")
    with source.open("rb") as f:
        ids = list(itertools.islice(records(family, f, digest == meta["held_sha256"]), r["start"], r["end"]))
    data = json.dumps(ids, ensure_ascii=False, separators=(",", ":")).encode()
    if len(ids) != 50000 or hashlib.sha256(data).hexdigest() != r["fingerprint"]:
        raise ValueError("Ordered window does not match the registered window")
    with dest.open("xb") as out:
        out.write(data)
    print(window, len(ids), r["fingerprint"])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="task", required=True)
    f = subs.add_parser("fetch")
    f.add_argument("family", choices=SOURCES)
    f.add_argument("output", type=Path)
    q = subs.add_parser("project")
    q.add_argument("window", choices=WINDOWS)
    q.add_argument("source", type=Path)
    q.add_argument("output", type=Path)
    args = p.parse_args()
    if args.task == "fetch":
        fetch(args.family, args.output)
    else:
        project(args.window, args.source, args.output)


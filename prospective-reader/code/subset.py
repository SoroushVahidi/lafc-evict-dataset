"""Read a versioned cluster26 projection, authenticating both representations."""
import gzip
import hashlib
import json
from pathlib import Path

METADATA = Path(__file__).resolve().parents[1] / "metadata" / "twemcache-v1.json"


def load_window(directory, name, expected):
    spec = json.loads(METADATA.read_text())[name]
    if spec["sha256"] != expected:
        raise ValueError(f"Unregistered ordered digest for {name}")
    with (directory / spec["file"]).open("rb") as stream:
        compressed = stream.read(spec["compressed_bytes"] + 1)
    if (len(compressed) != spec["compressed_bytes"] or
            hashlib.sha256(compressed).hexdigest() != spec["compressed_sha256"]):
        raise ValueError(f"Compressed window checksum mismatch for {name}")
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as archive:
        data = archive.read(spec["bytes"] + 1)
    if len(data) != spec["bytes"] or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Ordered window checksum mismatch for {name}")
    keys = json.loads(data)
    if len(keys) != spec["requests"] or not all(isinstance(k, str) and k for k in keys):
        raise ValueError(f"Invalid key sequence for {name}")
    return data

"""Check the three published windows and reject truncation, corruption and substitution."""
import json
import tempfile
from pathlib import Path
from subset import METADATA, load_window
from windows import WINDOWS


def main():
    specs = json.loads(METADATA.read_text())
    root = METADATA.parents[1] / "data" / "twemcache-v1"
    names = sorted(specs)
    assert set(names) == {n for n, info in WINDOWS.items() if info["family"] == "twemcache"}
    for name in names:
        data = load_window(root, name, WINDOWS[name]["fingerprint"])
        assert len(json.loads(data)) == 50000
    name = names[0]
    file = specs[name]["file"]
    raw = (root / file).read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for invalid in (raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1]), (root / specs[names[1]]["file"]).read_bytes()):
            (directory / file).write_bytes(invalid)
            try:
                load_window(directory, name, WINDOWS[name]["fingerprint"])
            except ValueError:
                continue
            raise AssertionError("Invalid input accepted")
    print("Three complete windows passed. Truncation, corruption and substitution were rejected.")


if __name__ == "__main__":
    main()

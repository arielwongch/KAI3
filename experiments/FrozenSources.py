"""Match reviewed module relocations against pre-move replay manifests."""
from hashlib import sha256
import json
from pathlib import Path

_RELOCATIONS = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))


def historical_source(path):
    """Reuse an old identity only for the exact registered source after relocation."""
    if path.suffix != ".py":
        return path.name, sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    digest = sha256(path.read_text(encoding="utf-8-sig").encode()).hexdigest()
    record = _RELOCATIONS.get(path.name)
    if record and record["relocated_sha256"] == digest:
        return record["original"], record["original_sha256"]
    return path.name, digest

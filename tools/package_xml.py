"""Repack the exact XML sources named in the published national inventory."""
import argparse
import gzip
import hashlib
import json
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive")
parser.add_argument("output")
args = parser.parse_args()
with ZipFile(args.archive) as source, ZipFile(args.output, "w") as bundle, gzip.open("corpus/finlex.jsonl.gz", "rt") as inventory:
    for act in map(json.loads, inventory):
        name = f"{act['work'][1:]}/fin@{act['version']}/main.xml"
        raw = source.read(name)
        if hashlib.sha256(raw).hexdigest() != act["sha256"]:
            raise ValueError(f"Source differs from inventory: {name}")
        info = ZipInfo(name)
        bundle.writestr(info, raw, compress_type=ZIP_DEFLATED)

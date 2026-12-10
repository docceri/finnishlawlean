"""Generate the occurrence ledger, national report and kernel-checkable Lean claims."""
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import gzip
import io
import json
import re
from pathlib import Path

STATUSES = ("resolved", "missing", "ambiguous", "unavailable", "outside")


@contextmanager
def csv_file(path):
    with open(path, "wb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
            yield csv.writer(stream, lineterminator="\n")


def column(values):
    width = max(values, default=0).bit_length() or 1
    blocks = []
    for i in range(0, len(values), 64):
        block = sum(value << (j * width) for j, value in enumerate(values[i:i+64]))
        blocks.append(hex(block))
    return f"⟨{len(values)}, {width}, #[{','.join(blocks)}]⟩"


def target_claim(act, links):
    # Reference results use literal string comparisons, independently of the
    # numeric path encoding that Lean uses to verify them.
    ids = [re.sub(r"v[0-9]{8}(?=__|$)", "", path) for path in act["ids"]] if act else []
    exact = Counter(ids)
    suffix = Counter()
    paths = {frag for _, _, _, frag in links if frag}
    tokens = {}
    depth = 1
    if paths and ids:
        paths.update(ids)
    for path in sorted(paths):
        parts = path.split("__")
        depth = max(depth, len(parts))
        for part in parts:
            if part not in tokens:
                tokens[part] = len(tokens) + 1
    width = max(1, len(tokens).bit_length())

    def encode(path):
        value = 0
        parts = path.split("__")
        for part in reversed(parts):
            value = (value << width) + tokens[part]
        slack = width * (depth - len(parts))
        return value << slack, slack

    # Whole-document queries need only the catalogue membership flag.
    codes = []
    if paths:
        for path in ids:
            codes.append(encode(path)[0])
            while "__" in path:
                path = path.split("__", 1)[1]
                suffix[path] += 1
        codes.sort()

    kind = (1 if act["incomplete"] else 2) if act else 0
    keys, spaces, statuses = [], [], []
    for _, _, _, frag in links:
        key, space = encode(frag) if frag else (0, 0)
        keys.append(key)
        spaces.append(space)
        if not act:
            result = 4
        elif not frag:
            result = 0
        elif exact[frag] or suffix[frag]:
            matches = exact[frag] or suffix[frag]
            result = 0 if matches == 1 else 2
        else:
            result = 3 if act["incomplete"] else 1
        statuses.append(result)
    claim = f"check {kind} " + " ".join(column(c) for c in (codes, keys, spaces, statuses))
    return claim, statuses


def main():
    with gzip.open("corpus/finlex.jsonl.gz", "rt") as f:
        acts = {a["work"]: a for a in map(json.loads, f)}
    incoming = defaultdict(list)
    for work, act in acts.items():
        for ordinal, (location, href) in enumerate(act["refs"], 1):
            target, _, frag = href.partition("#")
            if not href or href.endswith("#") or "#" in frag:
                raise ValueError(f"Unsupported link syntax: {work} {href!r}")
            incoming[target or work].append((work, ordinal, location, frag))
    gen = Path("FinnishLaw/Generated")
    gen.mkdir(exist_ok=True)
    totals, in_force, classes = Counter(), Counter(), Counter()
    imports, claims = [], []
    def flush():
        name = f"Batch{len(imports):03}"
        imports.append("import FinnishLaw.Generated." + name)
        header = "import FinnishLaw.National\nopen FinnishLaw.National\nset_option maxHeartbeats 0\nset_option maxRecDepth 100000\n"
        (gen / (name + ".lean")).write_text(header + "\n".join(claims) + "\n")
        claims.clear()

    with csv_file("results/references.csv.gz") as ledger, open("results/missing.csv", "w", newline="") as f:
        missing = csv.writer(f, lineterminator="\n")
        header = ["source", "ordinal", "source_eId", "href", "status", "source_in_force", "target_in_force", "theorem", "query_index"]
        ledger.writerow(header)
        missing.writerow(header)
        for group, (target, links) in enumerate(sorted(incoming.items())):
            act = acts.get(target)
            claim, statuses = target_claim(act, links)
            theorem = f"finlexTarget{group}"
            claims.append(f"-- {target}\ntheorem {theorem} : {claim} = true := by decide +kernel\n")
            for i, ((work, ordinal, location, frag), status) in enumerate(zip(links, statuses, strict=True)):
                label = STATUSES[status]
                href = acts[work]["refs"][ordinal-1][1]
                row = [work, ordinal, location, href, label, acts[work]["in_force"], act["in_force"] if act else "", theorem, i]
                ledger.writerow(row)
                totals[label] += 1
                if acts[work]["in_force"] == "true":
                    in_force[label] += 1
                if label == "missing":
                    missing.writerow(row)
                if label == "outside":
                    classes["/".join(target.split("/")[:5])] += 1
            if len(claims) >= 300:
                flush()
    if claims:
        flush()
    Path("FinnishLaw/Corpus.lean").write_text("\n".join(imports) + "\n")
    for path in gen.glob("Batch*.lean"):
        if f"import FinnishLaw.Generated.{path.stem}" not in imports:
            path.unlink()
    with csv_file("results/works.csv.gz") as out:
        out.writerow(["work", "title", "version", "in_force", "body_unavailable", "identifiers", "references", "xml_sha256"])
        for a in acts.values():
            out.writerow([a["work"], a["title"], a["version"], a["in_force"], a["incomplete"], len(a["ids"]), len(a["refs"]), a["sha256"]])
    summary = dict(works=len(acts), body_unavailable=sum(a["incomplete"] for a in acts.values()),
                   in_force_works=sum(a["in_force"]=="true" for a in acts.values()),
                   identifiers=sum(len(a["ids"]) for a in acts.values()), references=sum(totals.values()),
                   statuses=totals, sources_marked_in_force=in_force, outside_by_collection=classes,
                   target_theorems=len(incoming))
    Path("results/summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

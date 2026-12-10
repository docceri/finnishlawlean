"""Extract the latest numbered Finnish expression of each work in a Finlex bulk ZIP."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

AKN = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
FIN = "{http://data.finlex.fi/schema/finlex}"
SOURCE = "https://www.finlex.fi/files/open-data/archives/statute-consolidated.zip"


def extract(raw, work, version):
    act = ET.fromstring(raw).find(AKN + "act")
    identifier = act.find(f"./{AKN}meta/{AKN}identification/{AKN}FRBRExpression/{AKN}FRBRthis")
    if identifier.get("value") != f"{work}/fin@{version}/!main":
        raise ValueError(f"Expression identity differs from archive path in {work}")
    body = act.find(AKN + "body")
    ids, refs = [], []
    def visit(node, parent):
        if "eId" in node.attrib:
            parent = node.attrib["eId"]
            ids.append(parent)
        if node.tag == AKN + "ref":
            refs.append([parent, node.get("href", "")])
        for child in node:
            visit(child, parent)
    if body is not None:
        visit(body, "")
    title = act.find(f"./{AKN}preface//{AKN}docTitle")
    flag = act.find(f"./{AKN}meta/{AKN}proprietary/{FIN}isInForce")
    unavailable = body is None or any(n.get("name") == "contentAbsent" for n in body.iter())
    return dict(work=work, version=version, sha256=hashlib.sha256(raw).hexdigest(),
                title=" ".join("".join(title.itertext()).split()) if title is not None else "",
                in_force=flag.get("value") if flag is not None else None,
                incomplete=unavailable, ids=ids, refs=refs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    expressions = defaultdict(list)
    languages = Counter()
    with ZipFile(args.archive) as z:
        works = set()
        for name in z.namelist():
            if not name.endswith("/main.xml"):
                continue
            match = re.fullmatch(r"(akn/fi/act/statute-consolidated/[^/]+/[^/]+)/(fin|swe)@(\d*)/main.xml", name)
            if not match:
                raise ValueError(name)
            work, lang, version = match.groups()
            works.add(work)
            languages[lang] += 1
            if lang == "fin":
                expressions[work].append((int(version or -1), name, version))
        with open("corpus/finlex.jsonl.gz.tmp", "wb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as out:
            for work, versions in sorted(expressions.items()):
                _, name, version = max(versions)
                raw = z.read(name)
                record = extract(raw, "/" + work, version)
                out.write((json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    Path("corpus/finlex.jsonl.gz.tmp").replace("corpus/finlex.jsonl.gz")
    metadata = dict(source=SOURCE, archive_sha256=digest, archive_bytes=args.archive.stat().st_size,
                    works=len(works), finnish_works=len(expressions), expressions=dict(languages),
                    without_finnish=sorted(works - expressions.keys()))
    Path("corpus/archive.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

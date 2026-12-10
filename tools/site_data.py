"""Build the public browse indexes from the same ledger as the Lean claims."""
import csv
from collections import defaultdict
import gzip
import json
from pathlib import Path

root = Path("docs/data")
root.mkdir(parents=True, exist_ok=True)


def save(name, value):
    (root / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")


years = defaultdict(list)
with gzip.open("results/works.csv.gz", "rt") as f:
    for row in csv.DictReader(f):
        year, number = row["work"].split("/")[-2:]
        years[year].append([number, row["title"], row["in_force"], row["body_unavailable"] == "True", int(row["references"])])
for year, rows in years.items():
    save(year + ".json", sorted(rows, key=lambda a: (int(a[0].split("-")[0]), a[0])))
save("years.json", sorted(years, reverse=True))
with open("results/missing.csv") as f:
    save("missing.json", [[r["source"].split("/")[-2:], r["source_eId"], r["href"], r["source_in_force"]] for r in csv.DictReader(f)])
save("summary.json", json.loads(Path("results/summary.json").read_text()))

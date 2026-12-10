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

# Keep the date, release link and visible counts in step with the browse data.
from datetime import date
from string import Template
import sys

snapshot_file = root / "snapshot.json"
if len(sys.argv) == 3:
    snapshot = dict(date=sys.argv[1], tag=sys.argv[2])
    save("snapshot.json", snapshot)
else:
    snapshot = json.loads(snapshot_file.read_text())
stamp = date.fromisoformat(snapshot["date"])
summary = json.loads((root / "summary.json").read_text())
numbers = dict(works=summary["works"], references=summary["references"],
               with_body=summary["works"] - summary["body_unavailable"],
               body_unavailable=summary["body_unavailable"],
               active_missing=summary["sources_marked_in_force"].get("missing", 0))
for status in ("resolved", "missing", "ambiguous", "unavailable", "outside"):
    numbers[status] = summary["statuses"].get(status, 0)
formatted = {key: f"{value:,}".replace(",", " ") for key, value in numbers.items()}
html = Template(Path("tools/index.fi.html").read_text()).substitute(
    formatted, date=f"{stamp.day}.{stamp.month}.{stamp.year}", tag=snapshot["tag"])
Path("docs/index.html").write_text(html)

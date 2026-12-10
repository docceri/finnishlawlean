# Finnish Law in Lean

[Browse the act catalogue and findings](https://docceri.github.io/finnishlawlean/) · [Download the Finnish XML snapshot and results](https://github.com/docceri/finnishlawlean/releases/tag/2026-12-09)

A Lean 4 cross-reference audit of the full **Finnish-language Finlex consolidated legislation collection**. The 9 December 2026 archive contains 56,569 distinct works. We selected one Finnish expression per work and recorded 891,887 body identifiers and 93,175 tagged reference occurrences.

This project follows the example of **Ruben de Groot ([@degrootruben](https://github.com/degrootruben))**, creator of [lean-dutch-law](https://github.com/degrootruben/lean-dutch-law). Credit to Ruben for the approach of representing a national legislation collection as data and using Lean to check cross-references. The Finnish importer, matching rules and proofs were developed for Finlex.

## Results

| Classification | All source works | From sources Finlex marks in force |
|---|---:|---:|
| Resolved | 59,574 | 34,985 |
| Missing target identifier | 355 | 117 |
| Ambiguous target | 139 | 90 |
| Target body unavailable | 28 | 7 |
| Target document outside this collection | 33,079 | 21,330 |
| **Total occurrences** | **93,175** | **56,529** |

The 355 rows are candidates for review. Several occurrences can refer to the same target. Some sources and targets are repealed, some links refer to historical versions, and the XML contains editorial material. A structural match can also point to a provision marked repealed. Legal effect, correctness of the citation in context and applicability on a particular date require separate review.

[Missing rows](results/missing.csv) · [Every tagged reference with source location and proof index](results/references.csv.gz) · [All works, titles, versions, force flags and XML digests](results/works.csv.gz) · [Machine-readable totals](results/summary.json)

The [Finnish review of all 117 flagged occurrences in sources marked in force](https://docceri.github.io/finnishlawlean/tarkistus-2026-12-09.html) includes a row-level verdict, evidence and links to Finlex. It concerns the 9 December 2026 snapshot.

## Coverage

Finlex lists the download as *Updated legislation*. It covers acts, decrees and other works in its consolidated collection. We selected the greatest numeric Finnish expression identifier for each work, using the unnumbered Finnish expression when it was the only one available. The archive had 66,502 Finnish expressions and 66,498 Swedish expressions. All 56,569 works had at least one Finnish expression. Of these, 38,891 selected records carry Finlex’s in-force flag.

9,006 records supplied body content. For 47,563, the body was absent or Finlex marked the content unavailable. A document-only link can still resolve to one of these catalogue records. Of the 33,079 occurrences pointing outside the inventory, 23,116 target government proposals, 9,962 target the separate Statute Book and one targets an unlisted consolidated work. Swedish texts, separate Finlex collections, ordinary web links and citations present only in prose are outside these results.

## What Lean checked

1. Python extracts every Akoma Ntoso `ref` and every `eId` inside the selected `act/body`. Each occurrence retains its source work, ordinal and nearest enclosing identifier. The [snapshot projection](corpus/finlex.jsonl.gz) preserves raw identifiers and links. The [archive manifest](corpus/archive.json) identifies the original bulk download by SHA-256.
2. Within each target work, the importer strips numeric amendment markers of the form `vYYYYNNNN` at component boundaries. The checker prefers an exact path, then accepts a unique path ending in the cited components. Multiple matching exact paths, or multiple suffix matches without an exact match, are ambiguous.
3. Python assigns expected classifications by counting literal paths. Separately, it encodes reversed path components as fixed-width integers. Equality identifies an exact path and a prefix interval identifies possible suffix matches. Sorting these integers allows Lean to search for the first two candidates. Finlex extraction, version selection, normalization, sorting, the numeric encoding and correspondence to the CSV are inputs to the proof.
4. Lean 4.19.0 checks 17,760 target theorems with kernel reduction. Each compares the expected classification of **every occurrence for that target** against the Lean resolver. The [national resolver](FinnishLaw/National.lean) and [full proof import](FinnishLaw/Corpus.lean) are included. The proof covers the imported data under these matching rules.

**A correction from the four-act pilot.** Section 2(5) of Act 808/2019 cites section 3 a of Act 434/2003. Finlex stores its identifier as `part_1__chp_1__sec_3av20190809`. The initial literal matcher missed the amendment suffix. The national check resolves it, and the corrected four-act regression has 13 resolved, zero missing and 148 outside its sample. [Source act](https://www.finlex.fi/fi/lainsaadanto/2019/808) · [Target act](https://www.finlex.fi/fi/lainsaadanto/2003/434)

## Reproduce

With Lean 4.19.0 (see `lean-toolchain`) and Python 3.11 or newer, run from the project root:

```sh
python3 tools/check_national.py
lake build
python3 tools/site_data.py
```

The build imports all national proofs and the four-act regression. The checked-in projection makes these steps reproducible offline once Lean is installed. On machines with limited memory, build the generated batches sequentially before the final build:

```sh
for path in FinnishLaw/Generated/Batch*.lean; do
  name=$(basename "$path" .lean)
  lake build "FinnishLaw.Generated.$name" || exit 1
done
lake build
```

To audit the XML import independently, download the **finlex-finnish-2026-12-09.zip** release asset. It contains byte-preserved XML in the original paths for all selected works. Every XML hash is in the works inventory. Run `python3 tools/extract_corpus.py /path/to/original-bulk.zip` to recreate the projection and archive inventory from the original bilingual archive. Finlex updates its public archive daily, so compare the input hash with the manifest when reproducing this snapshot.

## Data attribution

Source material from [Finlex open data](https://www.finlex.fi/en/open-data/download-materials), a service of Finland’s Ministry of Justice and Legal Register Centre, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The release repackages the selected Finnish XML. The catalogue, reference ledger, normalized identifiers, proofs and website are transformations. See the [Finlex data terms](https://www.finlex.fi/en/faq). Consult [Finlex](https://www.finlex.fi/fi/lainsaadanto) for official source publications.

## Monthly refresh

GitHub Actions downloads the Finnish consolidated collection on the first of each month at 04:17 UTC. It regenerates the data, builds every Lean proof and publishes changed snapshots to GitHub Releases and the Finnish Pages site. The figures and manual audit for 9 December 2026 above describe that dated snapshot. [Refresh runs](https://github.com/docceri/finnishlawlean/actions/workflows/monthly-finlex.yml) · [Latest release](https://github.com/docceri/finnishlawlean/releases/latest)

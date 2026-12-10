#!/usr/bin/env bash
# Called after the complete Lean build in the monthly workflow.
set -euo pipefail

archive_id=$(python3 -c 'import json; print(json.load(open("corpus/archive.json"))["archive_sha256"][:12])')
tag="finlex-$SNAPSHOT-$archive_id"
if ! git diff --quiet HEAD -- corpus/archive.json; then
  python3 tools/package_xml.py "$RUNNER_TEMP/finlex.zip" "$RUNNER_TEMP/finlex-finnish-$SNAPSHOT.zip"
  python3 tools/site_data.py "$SNAPSHOT" "$tag"
  git config user.name 'github-actions[bot]'
  git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
  git add corpus FinnishLaw/Generated FinnishLaw/Corpus.lean results docs
  git commit -m "Päivitä Finlex-aineisto $SNAPSHOT"

  # Stage assets as a draft. Retries reuse it and replace partial uploads.
  if ! gh release view "$tag" > /dev/null 2>&1; then
    gh release create "$tag" --draft --target main --title "Finlex · $SNAPSHOT" \
      --notes "Suomenkielinen ajantasainen lainsäädäntö, viiterekisteri ja Lean-tarkistuksen tulokset. Lähde: Finlex (CC BY 4.0). XML on pakattu uudelleen ja viitteet on luokiteltu."
  fi
  if [[ $(gh release view "$tag" --json isDraft --jq .isDraft) == true ]]; then
    gh release upload "$tag" --clobber "$RUNNER_TEMP/finlex-finnish-$SNAPSHOT.zip" results/{works.csv.gz,references.csv.gz,missing.csv,summary.json} corpus/archive.json
  fi
  git push origin HEAD:main
fi

# Recover publication if a previous run pushed main before publishing the draft.
if gh release view "$tag" --json isDraft --jq .isDraft 2>/dev/null | grep -qx true; then
  gh release edit "$tag" --target "$(git rev-parse HEAD)" --draft=false --latest
fi
# A push with GITHUB_TOKEN does not start a branch-based Pages build by itself.
gh api --method POST "repos/$GITHUB_REPOSITORY/pages/builds" --silent
cat results/summary.json >> "$GITHUB_STEP_SUMMARY"

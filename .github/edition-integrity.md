# Scholarly edition integrity

The initial trusted source is the merged PR #60 commit
`d1043072d35c1dce731f10c1939d3acdcfafe60b` (2026-12-14).
That PR documents a web/Word/PDF content review; the guard does not repeat PDF
text extraction or infer that a new pair is substantively equivalent.

`python3 .github/scripts/check_site.py` still runs all existing site, metadata,
privacy, accessibility-related and archive checks. The new module independently
reads the reviewed commit, compares normalized article content with the current
working tree, checks both downloads against the reviewed register and bytes,
validates the Word package and ensures the article links directly to both files.
It fails closed if the source commit is absent. Use a full Git checkout.

## What is protected

- Title, subtitle, abstract, suggested citation, published date, credited author,
  references, evidence limitations, findings and recommendations within `main`.
- Exact text after whitespace/entity normalization, link labels and destinations,
  ordered table/list boundaries and cell/item contents, and local research figure
  bytes and alternative text. No fuzzy or similarity threshold is used.
- Both edition files, version/revision identity, safe local filenames, SHA-256,
  direct article links and an editable-text DOCX package (not macros or arbitrary ZIP).
- Previously registered works and preserved assets from PR #60 and the preceding
  main/PR-base register. Earlier approved pairs must be retained byte-for-byte
  under their original names and recorded in `preserved_assets`.

Ordinary CSS, wrapper classes, indentation, equivalent character references,
inline styling, site navigation, table of contents, related cards, download-button
labels, displayed reading time and cosmetic Updated date do not trigger a new
edition. The registered research revision and suggested citation remain protected.
Research tables and lists are semantic content, not decorative layout. A change
in a figure file, reference destination, or punctuation is intentionally treated
conservatively as review-worthy. Exclusions are reserved for existing page
furniture; do not place research claims inside them.

This is a source/edition drift guard, not an adversarial security boundary or a
browser accessibility audit. It does not infer visual equivalence of rewritten
figures, evaluate external evidence, detect arbitrary CSS-based concealment,
compare extracted PDF/Word text on every run, or certify Word accessibility.
Existing browser and analytics tests remain necessary. No external requests are
made and no article text or private data is sent or logged by this module.

## When research really changes

1. Prepare the revised canonical article and BOTH matching documents with new
   versioned filenames. Preserve the previous files, links, register entries,
   authorship, dates and research limitations. Add the prior pair to
   `preserved_assets` with its exact Git blob SHA-1 and byte length.
2. Independently review web vs Word and Word vs searchable PDF text, references,
   graphics, accessibility and date/version labels. Record the findings. No
   publication or GitHub action without the owner's explicit scoped approval.
3. In a review branch, after approval to commit, make a content commit containing
   the revised article, both files and updated register hashes/revision (do not
   change the baseline automatically). Obtain and record the exact full commit
   SHA for each reviewed work. Add `edition_source_commit` to that publication
   record in a subsequent commit. The source commit must contain the matching
   register and both files and be reachable from the candidate. A web-only change
   cannot be re-baselined using the unchanged pair.
4. Run `python3 .github/scripts/check_site.py`,
   `python3 .github/scripts/test_edition_integrity.py`, and the existing analytics
   and browser checks. Review the exact diff and evidence. Obtain explicit merge
   and deployment approval. Use a merge commit, not squash/rebase, for edition
   updates so the reviewed source commit remains reachable from main.

The new safeguard also runs in the daily final check from main, using the main
version of both guard scripts and the prior register. A daily branch must include
current main; the checked head SHA is supplied to `gh pr merge`. This does not
replace repository branch protection or owner review. A concurrent change to main
still needs the repository's normal up-to-date/required-check policy.

## Offline regression tests

Run `python3 .github/scripts/test_edition_integrity.py`. Tests create disposable
local Git repositories, including synthetic reviewed editions and negative cases.
They never modify the actual repository or contact external services.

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

### December 15, 2026 editorial reconciliation

PR #62 (`02bf0f98461e9e91938224c7ac314b5db2b3d160`) changed the public
citation wording in all seven registered works, and the version-description
paragraphs in the prediction markets and MiUI briefs. The reviewed PR #60
research bodies, metadata, link destinations, register and edition files were
unchanged. Only those nine exact parsed paragraphs are recognized as equivalent
presentations of the original reviewed edition, and only for the original PR #60
source commit. The PR #62 commit must be reachable from the checked head.

The guard validates the actual PDF/Word links and hashes before mapping an exact
reviewed paragraph to its PR #60 form in memory. It does not change displayed
text, dates, register records, edition files or source commits. Future research
editions compare against their own source commit. There is no generic citation
exemption, fuzzy comparison, or prefix-only version-note exemption. The two
scholarly-summary version notes remain protected; ordinary download-button
labels remain furniture. Further edits inside the nine exact paragraph subtrees
require review even if they only change markup. Other ordinary layout changes
retain the existing policy.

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

## Daily publication: prepare, review, release

The daily workflow opens a pull request for review without changing repository contents.
`/publish`, `/approve` and approving reviews no longer merge or publish it.
GitHub may require a maintainer to approve CI runs for workflow-created PRs.
Permission to run CI is not permission to merge or deploy.

The Site check job validates the exact daily candidate, requires current main
in its ancestry, and rejects changes under `.github` except the publication
register. The existing site, edition and analytics scripts therefore match main
for daily updates. Publishing-control changes belong in a separate review PR.
This check is not an adversarial security boundary. Inspect the diff, including
any new files outside `.github`, before approving. Browser checks are required
for browser-facing changes; record applicable inherited evidence otherwise.

### Required release gate

Before releasing, confirm active main protection: PRs required, the GitHub
Actions `check` job required with strict up-to-date checks, no bypass (including
administrators), no force pushes or deletion. Keep merge commits enabled and
linear history disabled. Do not use squash, rebase, auto-merge or admin bypass.
Settings changes require separate owner approval. If protection is unavailable,
do not release under this process. Do not make direct pushes to main.

1. Review the final diff, Site check run and applicable browser evidence.
   For a registered research revision, complete the two-commit edition process.
2. Record the PR number, full head SHA, current main SHA, evidence links, and
   explicit owner approval for this exact merge and its Pages deployment.
   If either SHA changes, stop, update from main without rewriting reviewed
   edition commits, wait for the new checks and obtain fresh approval.
3. With a human-authenticated GitHub session (not the workflow GITHUB_TOKEN),
   verify the PR is open, ready, targets main, belongs to this repository and is
   mergeable. Verify both approved SHAs and required checks immediately before
   the merge. The following is an example for an already approved release;
   substitute only the exact reviewed values. Stop on any error.

   ```bash
   set -euo pipefail
   REPO=northstarcivicinstitute-hue/NCI-research-2
   PR=APPROVED_PR_NUMBER
   HEAD_SHA=APPROVED_FULL_HEAD_SHA
   BASE_SHA=APPROVED_FULL_MAIN_SHA
   [[ "$PR" =~ ^[0-9]+$ && "$HEAD_SHA" =~ ^[0-9a-f]{40}$ && "$BASE_SHA" =~ ^[0-9a-f]{40}$ ]]
   [ "$(gh api "repos/$REPO/pulls/$PR" --jq '.state == "open" and (.draft | not) and .mergeable == true and .base.ref == "main" and .head.repo.full_name == .base.repo.full_name')" = true ]
   [ "$(gh api "repos/$REPO/pulls/$PR" --jq .head.sha)" = "$HEAD_SHA" ]
   [ "$(gh api "repos/$REPO/branches/main" --jq .commit.sha)" = "$BASE_SHA" ]
   [ "$(gh api "repos/$REPO/compare/$BASE_SHA...$HEAD_SHA" --jq .behind_by)" = 0 ]
   gh pr checks "$PR" --repo "$REPO" --required
   # Only with confirmed strict branch protection and exact owner approval:
   gh pr merge "$PR" --repo "$REPO" --merge --match-head-commit "$HEAD_SHA"
   ```

   The head check binds the merge to the approved candidate. Strict required
   checks protect against a concurrent main update; the preliminary SHA read
   alone is not atomic. Never override a failed check or queue auto-merge.
4. Read the PR again and record `merged`, `merged_at` and `merge_commit_sha`.
   Confirm the merge commit contains the approved head and reviewed edition
   source commits in its ancestry. Report **merged; deployment pending** until
   a successful GitHub Pages build/deployment is identified for that exact merge
   SHA. A workflow GITHUB_TOKEN merge cannot be relied on to trigger Pages.
5. Verify the actual public URLs at nciresearch.org against the approved change
   (changed text or version labels and, where applicable, the downloaded PDF and
   DOCX SHA-256 values). Record the Pages run URL, checked URLs and timestamp.
   For an infrastructure-only release, verify the expected unchanged public
   pages and downloads plus the exact Pages run. Only then report **published**.
   A failed, missing or superseded deployment is not verified publication of
   this release. Investigate and obtain approval before a corrective action.

## Offline regression tests

Run `python3 .github/scripts/test_edition_integrity.py`. Tests create disposable
local Git repositories, including synthetic reviewed editions and negative cases.
They never modify the actual repository or contact external services.

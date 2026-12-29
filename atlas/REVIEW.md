# Atlas edition 2026-12-29.2

The second edition uses public main `487bf9d4f48c7e2f371e1699e0fdef74d495e7c6` as its evidence pin. The 48 paths cited by the first edition have identical Git blobs at both pins. The homepage, original studies and release workflow are outside this change.

## Second-pass coverage

The Atlas adds **34 entries, 61 claims and 38 directional relationships**, bringing the totals to 94 entries, 136 claims and 101 edges. The new shards cover 11 paper and mathematics records, eight runnable learning or implementation records, and 15 experimental or measurement records. Each relationship has a source and a directional statement.

- **Repository.** Of the 258 newly named paths, 239 were individually unreviewed at the old pin, ten are manuscript illustrations or previews previously counted among excluded art assets, and nine arrived with the first Atlas release. The ledger now names 685 of 22,359 paths. It distinguishes 506 canonical included paths, 179 duplicate paths, 2,948 scope exclusions and 18,726 paths without individual review. The graph cites 114 source files.
- **Pages.** The signed-out crawl checked all 127 prior file routes and 34 additional ones, plus the homepage directory alias. The 161 file routes all returned HTTP 200. There were 459 inferred published files at the evidence pin. The crawl additionally compared 27 small reviewed downloads with the pinned source bytes and verified 44 neural-export entries against their manifest sizes and digests. Coverage describes the site as it stood at the evidence pin, before this edition added the source groups page.
- **Copies and editions.** The duplicate ledger groups 227 paths into 48 sets sharing Git blob identity. It also verifies the September 26 compiler PDF byte-for-byte against its named archive member. Raster previews, editable sources and versions with changed behavior are labelled separately. The [source groups page](../deliverables_n22_24/master_explainer_2026_08_03/results/atlas/sources.html) provides ordinary text links to each reviewed group.
- **Omissions.** Three older reports named original CSVs absent from the evidence pin. The new graph omits quantitative assertions relying on those missing rows. Several related storyboards specify conceptual fixtures or how to assemble media. Those are recorded separately from executable evidence.

## Evidence and behavior checks

- Read the cited mathematical and paper passages. Validated all three PDFs against their physical page counts and content digests. Compared the September 22 and September 26 compiler revisions and their format companions. Recomputed the 64-formula token-output ratio from the archived 3,840 timing rows.
- Executed the eight published example commands locally. The renderer produced four selection steps. Nine selected pytest cases passed. The separate seeded check passed 400 ordinary Boolean formulas. Each exercise gives the input, expected result and executable command.
- Independently checked the new benchmark claims against the cited saved raw rows and summaries, keeping repetitions, hosts and timing boundaries separate. For P13 the 36-case outer ratio is 1.016459 and the reconstructed ratio is 1.052094. For the P14 synthetic recipe comparison, the case-balanced ratio is 1.050843 and the summed-median ratio is 0.989905. These are reanalyses of the published runs.
- Rebuild using `python3 -B atlas/inventory.py --check`, `python3 -B atlas/build.py`, `python3 -B atlas/build.py --check`, and `python3 -B atlas/test_registry.py`. The offline checks verify the archive-member comparison, PDF ranges, pinned sources, asset list and generated outputs. The existing homepage browser suite now visits each new reading path, the published paper link, a runnable command, a qualified benchmark and the source groups page.
- To revert this edition, revert its release commit on main through the ordinary Pages workflow. Recheck the prior edition’s homepage link, graph and citations. The first edition’s original review follows.

---

# Atlas edition 2026-12-29.1

## Release basis

Public main and [the prior Pages deployment](https://github.com/Relative0/Correspondence_Matrices/actions/runs/52585563858) resolved to `7a8e5519ed2ff3b5f26f45b87bb8194b2bb6cffc`. The December performance studies concern the older `7888cef` revision. Those two pins identify different things.

The Pages API reported workflow publishing. The push-to-main workflow copies 13 prepared HTML pages, the results tree and the generated neural export into its artifact. PR #6 is a separate unpublished site change. Its homepage-template hunk adds a reading route, and its workflow hunk changes the copy list. This edition adds a standalone homepage anchor and an earlier build check. It incorporates no branch-only content.

## Scope and independent checks

- The edition has 60 entries, 75 claims, 63 directional relationships and 230 citation uses across 48 pinned source files. Types include definitions, theorems, implementations, educational material, measured and reproduced studies, qualified findings, editorial interpretation, evidence collections and versions.
- The [coverage ledger](coverage.json) enumerates 427 paths from 22,340 repository files. Of those paths, 403 are included and 24 duplicate another selected file byte-for-byte. There were 2,958 explicit exclusions and 18,955 individually unreviewed paths. These include numerous historical records. Source discovery surfaced additional September API, historical live-output, educational, backend and replay records.
- The scoped crawl observed 127 of 454 inferred pre-Atlas publication files, plus the homepage directory alias. All 19 tested HTML routes and 108 selected data or manifest routes returned HTTP 200. Seventeen HTML routes matched pinned file bytes, and two neural routes matched each other. HEAD checks on downloads establish availability. The ledger distinguishes them from inspected source ranges and ZIP members.
- An independent graph-to-source audit recalculated the 72-formula December replay denominator and the September 216-formula Linux aggregation. It verified the 45-of-96 result using pre-dispatch regret. The editor corrected the timing boundary, the direction of a CSE/words relationship, the difference between a binary connective and a larger materialized relation, and a selector gate whose fitter never ran. The final edition preserves the held-out routing decision, the P15 timing gap, the absent native crossover and the post-exit preservation failure.
- The published finite-identity lab passed 1,048,576 signed alignment/fusion cases. The 24-axis packed-query example passed the three assertions and streamed 16,777,216 bits in 4,096 chunks. Checks of the earlier large-width results distinguished seed medians, sampled correctness and bounded stress cases.
- The public B-Theory conventions and the CM adaptations are described in [the maintenance guide](maintenance.html). The CM content and renderer are independently authored.

## Checks and rollback

Run from a checkout with the evidence revision present.

```sh
python3 -B atlas/inventory.py --check
python3 -B atlas/build.py --check
python3 -B atlas/test_registry.py
node --check docs/atlas/atlas-ui.js
```

Use the preparation step in `.github/workflows/publish-results-site.yml` for the deployable layout. The existing release verifier accepted all 13 legacy pages and their source downloads. The Atlas build check requires deterministic outputs and rejects unexpected public files. Its source check resolves the exact commit, validates each source span or archive member, and checks local links, live locators, IDs, aliases and edge endpoints.

```sh
python3 atlas/browser_check.py --base-url http://127.0.0.1:3000/Correspondence_Matrices/ --chromium /usr/bin/chromium
```

Browser checks cover the homepage entry at 1280, 390 and 320 CSS pixels, keyboard traversal, mobile menu behavior, back/forward, graph and static deep links, filters, aliases, empty results, concept-to-code, benchmark-to-evidence, original navigation and the JavaScript-disabled reading path. The Atlas initially loads its document, CSS and JavaScript. The authoring registries and the coverage download are outside that initial request path. Tests used Chromium viewport emulation. Physical phones and other browser engines were outside this pass.

To undo this edition, revert the publication and Atlas commits together in reverse order through the usual main-branch review path. Verify the previous homepage, downloads, applied page and Pages workflow receipt. The feature does not modify benchmark data or require a database migration.

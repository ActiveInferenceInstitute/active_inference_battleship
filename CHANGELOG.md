# Changelog

## Unreleased

- `scripts/paths.ts` honors `VAULT_ROOT`, as the README and CI already set it.
  When set, it must be an existing ancestor of the project; otherwise the
  nearest ancestor holding `vault.toml` and `Username/` is used as before. The
  gate and task scripts can now run from a checkout outside the GitVault layout
  without creating marker files. `tests/paths.test.ts` covers the override.

## 0.5.1 — 2026-12-01

Software release with the GNN `v5.4.0` pin and the renewed B1/BT05 evidence.
The published 0.5.0 manuscript edition and its Zenodo record
(DOI 10.5281/zenodo.23676081) are unchanged; no new archive is created.

- Set the software version to 0.5.1 in `package.json`, `project.json` and
  `CITATION.cff`. The dashboard footer and Guide and the CLI `--help` and
  `--version` read it from `project.json`. The new `project.json` field
  `manuscriptVersion` (0.5.0) names the manuscript edition. Rendering now checks
  `docs/manuscript/config.yaml` against that field, so the edition text is
  unchanged. The README, package guide and release landing pages name the
  v0.5.1 software release and the v0.5.0 manuscript release, and the release
  plan lists the commands that build the software assets.
- Renew the B1 and BT05 receipts at this release source, because `package.json`
  is a bound research input. The run repeated the preservation-first sequence
  of the earlier 2026-12-01 renewal with byte-identical frozen protocol and case
  files. All 128 B1 cases, the summaries and analytic values, and all 1,280
  BT05 searches are identical to the superseded receipts; `summary.csv` and
  `comparisons.csv` are byte-identical. Only the `package.json` digest, the
  timestamps and the digests that chain them changed. The superseded receipts
  remain at `d30e389`.
- Point the README lecture video link at the asset's published name.
- Run the HTML reader cameras and reader checks against the renewed edition
  (owner direction, 2026-12-01). At `d085aca` the edition was rendered again;
  its HTML `index.html` is byte-identical to the #35 render. Then
  `bun run manuscript:pages`, `bun run test:manuscript` (65 tests) and
  `bun run manuscript:verify` passed. `capture-manuscript.ts` passed all six
  width/theme configurations with 344 captures, 896 focused-math and 896 blur
  states, six rejecting negative controls and no page errors; its paint gate
  checked 344 frames and 13,474 text rectangles with none missing.
  `capture-manuscript-menus.ts` traversed 23 menu paths in each of the six
  configurations, with 11 rejecting style controls and 234 captures.
  `capture-manuscript-zoom.ts`, run under Xvfb, confirmed native 200% zoom
  (layout width 1440 to 720, device-pixel ratio 1 to 2, outer width 1440, CSS
  zoom 1) with 309 captures; its paint gate checked 224 frames with none
  missing. The seven `test-reader-*` checks passed, and all 14 documented
  negative-control options exited nonzero. The captures and manifests are
  review evidence in the ignored `output/` directory; the repository tracks
  none of them.
- The reader text is set in Georgia, which the Linux camera host lacks. Under
  the Liberation Serif fallback the four-line title control could not reject,
  and that receipt was preserved as rejected evidence outside the repository.
  The accepted run used Gelasio, the OFL metric-compatible Georgia
  replacement, renamed locally to the Georgia family through a camera-only
  `FONTCONFIG_FILE`.
- Give Chrome a short per-run `TMPDIR` in the reader cameras and checks
  (`scripts/chrome-temporary.ts`). Chrome binds its singleton socket beneath
  `TMPDIR`, and a deep GitVault temporary directory exceeded the Unix socket
  path limit, so Chrome aborted at launch. Profiles, captures and receipts keep
  their GitVault locations. `scripts/paths.ts` and the receipt-bound dashboard
  capture script are unchanged, so the research receipts stay current.
- Run reader paint validation on `TEMPLATE_PYTHON`, as rendering does. It
  previously always used the template checkout's `.venv`.
- Restore `test-reader-failure.ts` after the `docs/manuscript` move: its
  fixture now links `docs/`, which the producer reads before launching Chrome.
- Renew the B1 and BT05 research receipts at the GNN `v5.4.0` pin under the
  owner's 2026-12-01 authorization, following the preservation-first sequence
  with byte-identical frozen protocol and case files. Every discrete result
  reproduces: all 128 B1 cases and 1,280 BT05 searches choose the same cells
  with the same outcomes, and `summary.csv` and `comparisons.csv` are
  byte-identical. Floating-point values differ by at most 7.8e-16. The renewed
  receipts bind the complete source inventories (865 B1 and 868 BT05 paths)
  and the actual Bun runtime. The superseded receipts
  remain in git history at `c6487e7` and in the `v0.5.0` release.
- Regenerate the eight dashboard captures with
  `scripts/capture-dashboard-for-manuscript.ts`, then the figures, opening
  plates and their receipts with `bun run manuscript:figures`. The owner
  accepted these regenerated assets on 2026-12-01. The captured game state,
  replay and analysis exports are unchanged.
- Restore manuscript rendering after the move to `docs/manuscript/`. The DOCX
  bibliography argument referenced an undefined name, the staged PDF workspace
  lacked the `../../docs/manuscript` sources that the preamble and the
  template's cover image resolve from `output/pdf`, and a design-contract test
  created its fixture directory without parents. The strategy results
  generator now emits the same `../../research/STRATEGY_STUDY.md` link as the
  committed section.
- Align `biome.json` with the pinned Biome 2.6.8 CLI and apply its formatter
  output to two scripts.
- Edition decision (owner, 2026-12-01): this GNN pin update keeps the published
  v0.5.0 edition and its Zenodo record (DOI 10.5281/zenodo.23676081). No new
  edition or archive is created; a later edition remains possible.
- Prepare genuine registry manifests and complete dependency payloads in a
  task-private online setup consumer, so cold hosted caches can satisfy the
  unchanged offline archive-consumer acceptance without modifying root tooling.
- Extend signal custody through preparation, atomically exchange edition
  generations under an OS-held publication lock, and reject pilot/production
  runtime disagreement without renewing retained scientific receipts.
- Qualify source/runtime inventory admission, invocation-private manuscript scratch,
  real pinned-parser controls and render-publication rejection with bounded
  governed tests. Preserve the existing pin, scientific corpus and editions.
- Replace the incomplete `research:strategies` example with the explicit-arm,
  preservation-first renewal contract. Scientific B1/BT05 renewal, full edition
  acceptance and release-policy decisions remain owner-held.
- Adopt the shared GNN–FEP reader: advance `models/gnn.pin.json` from `v5.0.3` (`8f293d9b`) to `v5.1.0` (`75c834bd`), the first revision of the estate pin containing `src/gnn/importers.py`. `scripts/parse_gnn.py` now runs `python -m gnn.importers check --repo . --require-pointer --workflow .github/workflows/ci.yml --job model-check` from the materialized pinned revision, and the compiled model is reimported at that revision. Delete this repository's own pin reader (`scripts/pin.ts`) and its pin-shape test; `scripts/gnn-source.ts` keeps only the git objects a fetch needs. Manuscript variables come from `gnn.importers.importer_variables` instead of an inline pin read, and `.github/GNN.md` records the adopted state. The interim "migration blocked" record is superseded. Merged as #17 (`674a436`); `bun run model:check` reports the pinned model current at that commit.
- Validate InstituteOS sidecar `docs[]` declarations relative to `.aii/` in the offline docs gate, preserving the original valid paths. Add a dated correction recording that the verified GNN bibliography replacement is already applied.
- Declare the canonical `gnn-importer-pin/v1` schema and a record date in `models/gnn.pin.json`. The importer now requires that schema instead of accepting an unlabeled pin, so the GNN reader's `pin-schema-legacy` warning is resolved.
- Assert the pinned tag and commit against the compiled artifact in the model suite, so a pin that drifts from `src/generated/model.json` fails a local gate rather than only the hosted GNN conformance job.
- Centralize gate selection in `scripts/run.ts`: default `fast` and legacy `check` cover lint, types, docs, and fast tests without builds, parser/package integration, or coverage. `all` retains full tests with coverage and the production build, deduplicating the pinned GNN check.
- Run the full gate in hosted job `model-check`, retaining the `gnn conformance (pinned)` display name and commit-pinned Bun/uv setup actions.
- Refresh the documentation hub, add a flat long-lived-document index, and link the run guide and generated gate timings. Document the unchanged GNN revision, gate aliases, historical-receipt boundaries, and separate browser/manuscript acceptance without hand-maintained current counts.
- Keep installed-package acceptance offline after locked setup; cached real dependencies and all consumer assertions remain mandatory.
- Resolve declared manuscript variables from the canonical pin into render-only copies, hash their inputs, and enforce the complete figure registry before rendering. Allow an explicit vault-local `TEMPLATE_PYTHON` without modifying the template checkout.
- Regenerate capture-bound manuscript opening assets from a real production dashboard capture; preserve local-only historical evidence paths as labels rather than broken public links.

## 0.5.0 — Organization and visual explanation edition

- Transfer the existing repository, history, and releases to the `ActiveInferenceInstitute` organization.
- Update current repository, Pages, release, package, citation, manuscript, and archive links. Retain the original Zenodo deposit and qualify dated acceptance records as historical.
- Add a five-stage interactive GNN walkthrough using the actual source and compiled specification digest. It explains the real build boundary without pretending to run Python in the browser.
- Add selected-action crosshairs and numeric readouts to the hit–information plot; make the complete legal-action table available on demand.
- Improve diagnostic chart hierarchy, highlight current observations, and provide bounded chart-entry motion with a reduced-motion alternative.
- Add a 20-minute narrated lecture with semantic model diagrams, actual posterior-weight changes, paired-effect intervals, dashboard footage, captions, transcript, and slides.
- Preserve the published scientific traces, 1,280 searches, and 24-comparison design. This is not a new scientific replication or efficacy claim.

## 0.4.0 — Initial public release

The original manuscript and companions remain archived at [DOI 10.5281/zenodo.23670188](https://doi.org/10.5281/zenodo.23670188). The earlier GitHub release remains in the transferred repository's history.

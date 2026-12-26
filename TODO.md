# TODO — Active Inference Battleship

Owner-facing forward backlog. Only real, verified items are listed; completed work
belongs in [CHANGELOG.md](CHANGELOG.md) and git history. See the
[documentation hub](docs/README.md), [flat index](docs/documentation-index.md), and
[run guide](docs/RUN_GUIDE.md) for the current commands and claim boundaries.
Current gate measurements belong in the
[generated timing document](docs/_generated/gate-timings.md), not this backlog.

## Documentation gaps

- [ ] The scholarship dossiers are dated snapshots (`SCHOLARSHIP_UPDATE_20261023.md`,
      `SCHOLARSHIP_BATTLESHIP_20261025.md`, `STRATEGY_SCHOLARSHIP_20261025.md`).
      Re-read and refresh them only when a citation or reading limit changes; do not
      rewrite history in place.

## Known defects and evidence limits

- [ ] The manuscript reader's earlier image-capture failure produced an
      uninstrumented `NaN`; the guarded readiness checks prevent recurrence but the
      original asset/transient cause is still unidentified (`docs/publication/MANUSCRIPT.md`).
- [ ] Two real pending font requests once caused a bounded readiness rejection after
      ~31,412 ms; the recovery path is tested, but no universal font-lifecycle cure is
      claimed (`docs/validation/MANUSCRIPT_ACCEPTANCE.md`).
- [ ] Full-suite Bun coverage covers imported modules, not the rendered UI, the
      Python GNN bridge, or the upstream parser pipeline. The default fast gate
      produces no coverage. Do not quote one coverage number as a whole-repository
      gate (`docs/validation/VERIFICATION.md`).
- [ ] The named release checklist in
      [`docs/RUN_GUIDE.md`](docs/RUN_GUIDE.md) keeps manuscript acceptance
      outside the `gate all` composition; check that it stays current before the
      next publication. Owner: the maintainer who owns `scripts/run.ts` and the
      release checklist.

## Environment prerequisites

- [ ] Fast development checks need Bun 1.4.4 or later.
      Full workflows also need `uv`, the pinned GNN checkout and a working
      parser environment selected by `GNN_PYTHON`.
      `bun run check` aliases fast and does not renew parser verification; use
      `bun run gate all` for the full release check.
      The bounded qualification selected existing compatible interpreters and
      passed real pinned-parser controls without changing provider bytes.
      This closes that selected-runtime proof, not the full release workflow.
- [ ] The HTML reader cameras need Google Chrome, a display for the native-zoom
      camera (Xvfb works), the rendered `output/web` served on port 5196, and
      Georgia or a metric-compatible substitute for the title negative control
      (`docs/publication/MANUSCRIPT.md`).
- [ ] Browser acceptance (`bun run test:e2e`) and the optional Lighthouse audit need
      real installed Chrome and a production `dist/` build. The dev server and preview
      use strict ports 5186 and 5187; a port conflict fails instead of falling back.

## Owner decisions

- [ ] Software is distributed as a GitHub release tarball (`"private": true`, no npm
      registry publication) and no separate software DOI is claimed. Revisit only as
      an explicit release decision, not as a documentation correction.
- [ ] Decide whether hosted job `model-check` (displayed as
      `gnn conformance (pinned)`) should be required by release-PR branch protection.
      It runs `bun run gate all`; the local GNN-only command remains
      `bun run model:check`. No branch-protection setting is asserted here; those
      settings belong to the organization admin, outside this repository.
- [ ] The Lighthouse performance audit is separate from functional acceptance. Decide
      whether a failing/missing performance report should block a release.

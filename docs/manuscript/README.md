# docs/manuscript/

Pandoc/Markdown sources for the paired-study manuscript and the HTML reader. The
manuscript derives the model, reports the paired strategy study, and retains the
original descriptive study. Generated figures live in `docs/manuscript/figures/`; do not
hand-edit generated outputs.

## What is here

| Path | Purpose |
| --- | --- |
| `00_00_frontmatter.md`, `00_abstract.md` | Opening and abstract. |
| `01_introduction.md` … `05_interpretation.md` | Main manuscript sections. |
| `09_references.md`, `references.bib` | Bibliography sources. |
| `10_reader.md` | HTML-only accessibility and geometry adapter for the MathJax reader. |
| `variables.json` | Declared bindings over the reader's `gnn-importer-variables/v1` map used by every rendered edition; no duplicated pin values. |
| `config.yaml`, `preamble.md`, `frontmatter.tex`, `docx.lua`, `web.css` | Pandoc and reader configuration. |

## Reproducing

The B1/BT05 research receipts were renewed at the GNN `v5.4.0` pin on
2026-12-01 ([research requalification issue](https://github.com/ActiveInferenceInstitute/active_inference_battleship/issues/30)),
so current `main` renders. The
[v0.5.0 release](https://github.com/ActiveInferenceInstitute/active_inference_battleship/releases/tag/v0.5.0)
contains the published editions; that pin update created no new edition.

Set `VAULT_ROOT` to the mounted GitVault ancestor of the project checkout.

```sh
: "${VAULT_ROOT:?Set VAULT_ROOT to the mounted GitVault root}"
export TEMPLATE_ROOT="${VAULT_ROOT}/Username/docxology/Public/template"
export TEMPLATE_PYTHON="${VAULT_ROOT}/Local/cache/active-inference-battleship/template-python/bin/python"
bun run manuscript:render
```

Use an existing compatible interpreter whose environment **and base Python** reside
on GitVault; the example selects the dedicated prepared local environment, not an
environment installed by this command. Without `TEMPLATE_PYTHON`, the wrapper uses
`TEMPLATE_ROOT/.venv/bin/python`.

The only render entry point is `scripts/manuscript.ts` → `research.manuscript`.
It resolves `{{GNN_VERSION}}`, `{{GNN_COMMIT}}`, and `{{GNN_REPOSITORY}}`
from `models/gnn.pin.json` through `variables.json`, using the pinned revision's
`gnn.importers` map rather than a local pin read. All numbered section sources
are hydrated into the template's canonical ignored `output/manuscript/` before PDF, HTML, or DOCX
rendering; authored files are never rewritten. Unknown/malformed tokens and
missing, changed, or unregistered figure assets fail preflight.

`bun run manuscript:figures` deliberately regenerates source-bound figures and
their registry; it is not required merely to render retained, current inputs.
Never edit generated figures or silently refresh their manifest to hide drift.

Native page inspection is a separate workflow:

```sh
# Requires an installed native LibreOffice executable (override SOFFICE if needed).
bun run manuscript:pages
bun run test:manuscript
bun run manuscript:verify
```

These commands also need the real render outputs; they are not implied by render
success.

The HTML reader cameras are a further separate workflow. Serve `output/web` on
`127.0.0.1:5196` (or set `MANUSCRIPT_URL`), then run
`bun scripts/capture-manuscript.ts`, `bun scripts/capture-manuscript-menus.ts`,
`bun scripts/capture-manuscript-zoom.ts` (visible Chrome; needs a display) and the
`scripts/test-reader-*.ts` checks. Their screenshots and manifests are written to
the ignored `output/` directory and are review evidence, not committed files.
Chrome receives a short per-run temporary directory so that its singleton socket
path fits the Unix limit; everything else stays on GitVault. Their paint validator
(`research.capture_pixels`) runs on the same `TEMPLATE_PYTHON` as rendering. The
reader text is set in Georgia; on a host without it, provide Georgia or a
metric-compatible substitute first (see the
[publication guide](../publication/MANUSCRIPT.md)), because the title
negative control depends on Georgia's line breaks. The historical default LibreOffice location is not currently installed
on the working machine. See the [manuscript publication guide](../publication/MANUSCRIPT.md) for
tool requirements, variable/snapshot custody, and historical verification limits.

# GitHub release and Zenodo archive

Software version **0.5.1**, December 1, 2026, from the **Active Inference Institute**. The [v0.5.1 release](https://github.com/ActiveInferenceInstitute/active_inference_battleship/releases/tag/v0.5.1) carries the model compiled with GNN v5.4.0 and the renewed B1/BT05 research receipts. Its downloads are the dashboard, the core package tarball, the source archive and `CITATION.cff`, bound by `SHA256SUMS`.

The manuscript edition remains **0.5.0**, October 26, 2026. Its PDF, Word, reader and lecture downloads are in the v0.5.0 release, and its archive is the DOI below. Version 0.5.1 creates no new Zenodo archive.

- [Live dashboard](https://activeinferenceinstitute.github.io/active_inference_battleship/) and [online manuscript](https://activeinferenceinstitute.github.io/active_inference_battleship/paper/), served by GitHub Pages.
- [Public source](https://github.com/ActiveInferenceInstitute/active_inference_battleship), the [exact v0.5.1 software release](https://github.com/ActiveInferenceInstitute/active_inference_battleship/releases/tag/v0.5.1) and the [v0.5.0 manuscript release](https://github.com/ActiveInferenceInstitute/active_inference_battleship/releases/tag/v0.5.0).
- [Manuscript and reproducibility archive: DOI 10.5281/zenodo.23676081](https://doi.org/10.5281/zenodo.23676081). The same DOI is printed on the PDF cover and in its abstract.
- Software: MIT. Manuscript, original figures, and research data: CC BY 4.0; cited works and third-party dependencies retain their own rights.
- The manuscript deposit contains its PDF and companion editions, browser dashboard, typed core tarball, and reproducibility source archive. No separate software DOI or registry publication is claimed.

## Citation and version identity

Use `CITATION.cff` for the manuscript citation. The DOI identifies this deposited manuscript and its companions. The GitHub tag identifies the exact source version; `SHA256SUMS` identifies downloadable artifact bytes. Both landing pages cross-reference one another. Historical source-bound audit records retain their original dates and limits; a release does not renew earlier independent numerical or visual verdicts.

## Reproduction and interpretation

The repository includes the [paired-study guide](../../research/STRATEGY_STUDY.md), exact protocol and case seeds, complete traces, full-precision analysis, and all 24 planned comparisons. It retains the original descriptive study separately. There are 256 paired units and 1,280 unique profile searches; repeated verification is not additional data. The [manuscript guide](MANUSCRIPT.md) distinguishes source validation, numerical checks, browser behavior, and rendered editions. Publication establishes availability, not unrestricted Battleship optimality, educational efficacy, or independent scientific replication.

The portable built dashboard and package consume the checked-in compiled GNN model. Full source/model reconstruction uses the pinned actual GNN parser and strict adapter described in [GNN_SPECIFICATION.md](../architecture/GNN_SPECIFICATION.md). The manuscript is built with the real docxology/template renderers, with source and output digests. Preserve companion directories when serving the HTML reader.

## Release verification

Before upload, build the dashboard and package, run their applicable tests, render and validate all three manuscript editions, and compare the source inventory with the public export. After publication, retrieve the GitHub tag/release and Zenodo record, verify artifact checksums and cross-links, and confirm the DOI on the deposited PDF cover. Publication receipts remain external to the source archive to avoid embedding credentials or incidental browser caches.

## Software release assets

Build the assets from a clean checkout of the release tag, after `bun install --frozen-lockfile` and with the pinned GNN checkout described in the [run guide](../RUN_GUIDE.md). `DEST` is a new, empty directory outside the checkout.

```sh
bun run build:package && bun run check:package
bun pm pack --ignore-scripts --filename "$DEST/active-inference-battleship-0.5.1.tgz"
bun x --no-install vite build --base ./ --outDir .cache/release-dashboard
(cd .cache/release-dashboard && zip -qrX "$DEST/active-inference-battleship-dashboard-v0.5.1.zip" .)
git archive --format=zip --prefix=active_inference_battleship-v0.5.1/ -o "$DEST/active-inference-battleship-source-v0.5.1.zip" v0.5.1
cp CITATION.cff "$DEST/"
(cd "$DEST" && shasum -a 256 * > SHA256SUMS)
```

The dashboard archive holds the built dashboard only. The paper reader and the rendered editions stay with the v0.5.0 manuscript release.

"""Real-file negative controls for the manuscript's research input gate."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import subprocess
import os
import sys
import select
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from research.manuscript import (ROOT, verify_results, require_input_snapshot, sha, project_metadata,
                                 render_input_paths, staged_render_output)
from research.source_inventory import source_paths
from research.editions import validate_calculations, validate_local_links, require_revision, VisibleText, validate_ink, validate_page_geometry, require_release_statement, validate_reading_pages
from research.capture_pixels import validate_text_pixels
from research.freeze import require_paint_coverage
from research.docx_reference import write_reference
from research.frontmatter import numbered_labels, verify_capture
from research.variables import hydrate_sources, hydrate_text, load_variables


class ManuscriptVariableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="battleship-variables-")
        self.root = Path(self.temp.name)
        for relative in ("docs/manuscript/variables.json", "models/gnn.pin.json", "research/variables.py",
                         *[str(path.relative_to(ROOT)) for path in sorted((ROOT / "docs" / "manuscript").glob("[0-9][0-9]_*.md"))]):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        self.source = self.root / "docs/manuscript/03_software_and_protocol.md"
        self.sources = sorted((self.root / "docs" / "manuscript").glob("[0-9][0-9]_*.md"))

    def tearDown(self):
        self.temp.cleanup()

    def test_declared_pin_hydrates_render_copies_without_editing_prose(self):
        originals = {path: path.read_bytes() for path in self.sources}
        pin = json.loads((self.root / "models/gnn.pin.json").read_text())
        variables, snapshot = load_variables(self.root)
        self.assertEqual(variables, {"GNN_VERSION": pin["tag"].removeprefix("v"),
                                     "GNN_COMMIT": pin["commit"],
                                     "GNN_REPOSITORY": pin["repository"]})
        self.assertEqual(set(snapshot), {"docs/manuscript/variables.json", "models/gnn.pin.json"})
        require_input_snapshot(self.root, snapshot)
        sources = hydrate_sources(self.sources, variables, self.root / "output/manuscript")
        self.assertEqual([path.name for path in sources], [path.name for path in self.sources])
        content = next(path for path in sources if path.name == self.source.name).read_text()
        self.assertIn(f'GNN {variables["GNN_VERSION"]} source revision: `{pin["commit"]}`', content)
        self.assertIn(f'https://github.com/{pin["repository"]}/tree/{pin["commit"]}', content)
        for path, authored in zip(sources, self.sources, strict=True):
            self.assertNotIn("{{", path.read_text())
            self.assertEqual(path.read_text(), hydrate_text(authored.read_text(), variables, authored))
            self.assertEqual(authored.read_bytes(), originals[authored])
        with self.assertRaisesRegex(ValueError, "cannot overwrite authored"):
            hydrate_sources([self.source], variables, self.source.parent)

    def test_pin_changes_are_derived_and_invalidate_the_old_snapshot(self):
        _, snapshot = load_variables(self.root)
        path = self.root / "models/gnn.pin.json"
        pin = json.loads(path.read_text())
        pin.update(tag="v99.2.1", commit="1" * 40)
        path.write_text(json.dumps(pin))
        with self.assertRaisesRegex(RuntimeError, "input changed during rendering: models/gnn.pin.json"):
            require_input_snapshot(self.root, snapshot)
        variables, snapshot = load_variables(self.root)
        self.assertEqual(variables["GNN_VERSION"], "99.2.1")
        self.assertEqual(variables["GNN_COMMIT"], "1" * 40)
        self.assertIn("1" * 40, hydrate_text(self.source.read_text(), variables, self.source))
        declaration = self.root / "docs/manuscript/variables.json"
        declaration.write_text(declaration.read_text() + "\n")
        with self.assertRaisesRegex(RuntimeError, "input changed during rendering: docs/manuscript/variables.json"):
            require_input_snapshot(self.root, snapshot)

    def test_unbound_or_malformed_tokens_fail_before_writing_any_copy(self):
        variables, _ = load_variables(self.root)
        bad = self.source.parent / "99_unbound.md"
        output = self.root / "output/manuscript"
        for token in ("{{UNDECLARED}}", "{{gnn_commit}}", "{{GNN_COMMIT"):
            with self.subTest(token=token):
                bad.write_text("Unresolved: " + token)
                with self.assertRaisesRegex(ValueError, "Unbound"):
                    hydrate_sources([self.source, bad], variables, output)
                self.assertFalse(output.exists())

    def test_missing_fields_and_wrong_source_schema_are_rejected(self):
        path = self.root / "models/gnn.pin.json"
        pin = json.loads(path.read_text())
        for change in ({"commit": None}, {"tag": "99.2.1"}, {"schema": "wrong-schema"}):
            with self.subTest(change=change):
                path.write_text(json.dumps({**pin, **change}))
                with self.assertRaises(ValueError):
                    load_variables(self.root)

    def test_hydrated_prose_and_driver_remain_snapshot_bound(self):
        variables, snapshot = load_variables(self.root)
        hydrated = hydrate_sources([self.source], variables, self.root / "output/manuscript")[0]
        driver = self.root / "research/variables.py"
        snapshot.update({str(path.relative_to(self.root)): sha(path)
                         for path in (self.source, hydrated, driver)})
        require_input_snapshot(self.root, snapshot)
        for path in (self.source, hydrated, driver):
            original = path.read_bytes()
            path.write_bytes(original + b"\nChanged rendering input\n")
            with self.assertRaisesRegex(RuntimeError, "input changed during rendering"):
                require_input_snapshot(self.root, snapshot)
            path.write_bytes(original)


class ResearchCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Produce a small, genuinely executed regression fixture. Never rebind
        # shipped historical traces to today's source hashes.
        cls.fixture = tempfile.TemporaryDirectory(prefix="battleship-producer-fixture-", dir=os.environ["TMPDIR"])
        cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_root = Path(cls.fixture.name)
        for relative in source_paths(ROOT, "descriptive"):
            target = cls.fixture_root/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/relative, target)
        protocol_path = cls.fixture_root/"research/protocol.json"
        protocol = json.loads(protocol_path.read_text())
        protocol.update(catalogueSizes=[16], seeds=[17])
        protocol_path.write_text(json.dumps(protocol))
        subprocess.run(["bun", str(cls.fixture_root/"scripts/research.ts")], cwd=cls.fixture_root,
                       env={**os.environ, "BATTLESHIP_RESEARCH_CONTEXT": ""},
                       check=True, capture_output=True, text=True, timeout=60)

    def test_reader_alternatives_require_real_complete_current_editions(self):
        from research.editions import require_reader_alternatives
        with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as directory:
            root = Path(directory)
            paths = ["web/index.html", "pdf/active_inference_battleship_combined.pdf",
                     "docx/active_inference_battleship.docx",
                     "web/editions/active_inference_battleship_combined.pdf",
                     "web/editions/active_inference_battleship.docx"]
            for relative in paths:
                target = root/"output"/relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT/"output"/relative, target)
            self.assertEqual(set(require_reader_alternatives(root)), {"Open PDF", "Open Word"})
            pdf = root/"output/web/editions/active_inference_battleship_combined.pdf"
            original = pdf.read_bytes()
            pdf.write_bytes(original[:100])
            with self.assertRaisesRegex(ValueError, "changed rendered alternative"):
                require_reader_alternatives(root)
            pdf.write_bytes(original)
            word = root/"output/web/editions/active_inference_battleship.docx"
            word.rename(word.with_suffix(".preserved"))
            with self.assertRaisesRegex(ValueError, "Missing or changed"):
                require_reader_alternatives(root)
            shutil.copy2(ROOT/"output/web/editions/active_inference_battleship.docx", word)
            html = root/"output/web/index.html"
            html.write_text(html.read_text().replace("editions/active_inference_battleship_combined.pdf", "unavailable.pdf"))
            with self.assertRaisesRegex(ValueError, "alternative link"):
                require_reader_alternatives(root)

    def test_reference_opening_rejects_the_unbalanced_tail_layout(self):
        from research.editions import require_reference_opening
        self.assertEqual(require_reference_opening(["Conclusions", "References\nFirst entry"]), 2)
        with self.assertRaisesRegex(ValueError, "fresh page"):
            require_reference_opening(["Conclusions\nReferences\nFirst entry"])
        with self.assertRaisesRegex(ValueError, "Missing Word"):
            require_reference_opening(["Conclusions"])

    def test_catalog_count_token_rejects_the_observed_wrap(self):
        from research.editions import require_unbroken_counts
        self.assertEqual(require_unbroken_counts({"4,096": 2}, ["4,096", "4,096"]), {"4,096": 2})
        with self.assertRaisesRegex(ValueError, "counts wrap"):
            require_unbroken_counts({"4,096": 2}, ["4,096", "4,09", "6"])

    def test_real_word_caption_with_raised_exponent_is_complete(self):
        import pdfplumber
        from research.editions import require_caption_containment
        directory = ROOT / "tests/fixtures"
        expected = json.loads((directory / "word-caption-superscript.json").read_text())["caption"]
        with pdfplumber.open(directory / "word-caption-superscript.pdf") as document:
            text = document.pages[0].extract_text()
        self.assertEqual(require_caption_containment([expected], [text]), 1)
        with self.assertRaisesRegex(ValueError, "caption splits across pages"):
            require_caption_containment([expected], [text.replace("Integer ties are exact", "", 1)])

    def test_caption_pagination_rejects_the_split_figure_one(self):
        from research.editions import require_caption_containment
        from research.docx_reference import require_caption_styles
        caption = "Figure 1: GNN declarations, dimensions, and public observations."
        self.assertEqual(require_caption_containment([caption], [caption]), 1)
        with self.assertRaisesRegex(ValueError, "caption splits across pages"):
            require_caption_containment([caption], ["Figure 1: GNN declarations,", "dimensions, and public observations."])
        path = self.root / "captions.docx"
        write_reference(path)
        with ZipFile(path) as archive:
            styles = ET.fromstring(archive.read("word/styles.xml"))
        require_caption_styles(styles)
        uri = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        styles.find(f"{{{uri}}}style[@{{{uri}}}styleId='ImageCaption']/{{{uri}}}pPr/{{{uri}}}keepLines").set(f"{{{uri}}}val", "0")
        with self.assertRaisesRegex(ValueError, "caption pagination"):
            require_caption_styles(styles)

    def test_word_theme_rejects_implicit_office_fallback(self):
        from research.docx_reference import require_theme_fonts, write_reference
        path = self.root / "fonts.docx"
        write_reference(path)
        with ZipFile(path) as archive:
            theme = ET.fromstring(archive.read("word/theme/theme1.xml"))
        require_theme_fonts(theme)
        theme.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}latin").set("typeface", "Aptos")
        with self.assertRaisesRegex(ValueError, "Liberation Serif"):
            require_theme_fonts(theme)

    def test_interval_page_containment_rejects_a_split_numeric_field(self):
        from research.editions import require_interval_containment
        interval = "−0.977 (−1.273, −0.695)"
        self.assertEqual(require_interval_containment([interval], ["Heading " + interval, "Other page"]), 1)
        with self.assertRaisesRegex(ValueError, "splits across pages"):
            require_interval_containment([interval], ["−0.977 (−1.273,", "−0.695)"])
        with self.assertRaisesRegex(ValueError, "Missing statistical"):
            require_interval_containment([], [interval])

    def test_complete_opening_caption_rejects_the_previous_pdf_omission(self):
        from research.frontmatter import opening_captions
        from research.numbering import require_opening_caption
        for caption in opening_captions():
            require_opening_caption("Heading\n" + caption + "\n1", caption)
            with self.assertRaisesRegex(ValueError, "complete authored caption"):
                require_opening_caption(caption[:80], caption)

    def test_word_rows_reject_missing_keep_policy(self):
        from research.docx_reference import require_unsplit_rows, keep_table_rows
        uri = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        path = self.root / "rows.docx"
        xml = f'<w:document xmlns:w="{uri}"><w:body><w:tbl><w:tr><w:tc><w:p><w:r><w:t>−0.977 (−1.273, −0.695)</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'
        with ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", xml)
            archive.writestr("unchanged.txt", b"Preserved archive member")
        with self.assertRaisesRegex(ValueError, "one physical page"):
            require_unsplit_rows(ET.fromstring(xml))
        self.assertEqual(keep_table_rows(path), 1)
        with ZipFile(path) as archive:
            document = ET.fromstring(archive.read("word/document.xml"))
            self.assertEqual(require_unsplit_rows(document), 1)
            self.assertEqual(archive.read("unchanged.txt"), b"Preserved archive member")
        document.find(f".//{{{uri}}}cantSplit").set(f"{{{uri}}}val", "0")
        with self.assertRaisesRegex(ValueError, "one physical page"):
            require_unsplit_rows(document)

    def test_rendered_intervals_reject_real_display_math_conversion(self):
        import re
        from research.editions import require_plain_statistical_intervals
        broken=(ROOT/"tests/fixtures/statistical-interval-display.tex").read_text()
        with self.assertRaisesRegex(ValueError,"became display math"):
            require_plain_statistical_intervals(broken)
        plain=broken.replace(r"\[","(").replace(r"\]",")").replace("{[}","(").replace("{]}",")")
        self.assertEqual(require_plain_statistical_intervals(plain),
                         {"tables":3,"comparisons":24,"displayMath":False})
        incomplete=re.sub(r"(?m)^256 & Random.*\n","",plain,count=1)
        with self.assertRaisesRegex(ValueError,"Incomplete rendered"):
            require_plain_statistical_intervals(incomplete)
        with self.assertRaisesRegex(ValueError,"Duplicate statistical"):
            require_plain_statistical_intervals(plain+plain)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="battleship-paper-")
        self.root = Path(self.temp.name)
        shutil.copytree(self.fixture_root, self.root, dirs_exist_ok=True)

    def tearDown(self):
        self.temp.cleanup()

    def mutate(self, transform):
        path = self.root/"research/generated/results.json"
        data = json.loads(path.read_text())
        transform(data)
        path.write_text(json.dumps(data))

    def test_fresh_owned_results(self):
        data = verify_results(self.root)
        self.assertEqual(len(data["cases"]), 4)
        self.assertEqual({row["seed"] for row in data["cases"]}, {17})
        self.assertEqual(data["protocolSha256"], sha(self.root/"research/protocol.json"))

    def test_historical_calculations_are_value_fixtures_not_current_receipts(self):
        data = json.loads((ROOT/"research/generated/results.json").read_text())
        result = validate_calculations(data)
        self.assertEqual(result["pairedEqualCounts"],32)
        self.assertEqual(result["pairedIdenticalShotOrder"],27)

    def test_all_displays_are_labeled_and_formalisms_resolve(self):
        labels = numbered_labels(ROOT)
        self.assertEqual(len(labels["equations"]), 10)
        self.assertEqual(len(labels["formalisms"]), 7)
        directory = self.root / "docs" / "manuscript"
        directory.mkdir(parents=True, exist_ok=True)
        model = directory / "02_model.md"
        software = directory / "03_software_and_protocol.md"
        for target in (model, software):
            shutil.copyfile(ROOT / "docs" / "manuscript" / target.name, target)
        original = model.read_text()
        self.assertEqual(numbered_labels(self.root), labels)
        model.write_text(original.replace(" {#eq:likelihood}", "", 1))
        with self.assertRaisesRegex(ValueError, "Unnumbered display"):
            numbered_labels(self.root)
        model.write_text(original.replace("#eq:posterior", "#eq:likelihood", 1))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            numbered_labels(self.root)
        model.write_text(original.replace("@def:belief", "@def:missing", 1))
        with self.assertRaisesRegex(ValueError, "Unresolved formalism reference"):
            numbered_labels(self.root)
        model.write_text(original.replace("#def:belief", "", 1))
        with self.assertRaisesRegex(ValueError, "Unlabeled or unnumbered formalism"):
            numbered_labels(self.root)
        model.write_text(original.replace(".definition #def:belief", ".definition .unnumbered #def:belief", 1))
        with self.assertRaisesRegex(ValueError, "Unlabeled or unnumbered formalism"):
            numbered_labels(self.root)

    def test_capture_custody_rejects_changed_pixels_and_data(self):
        receipt, _ = verify_capture(ROOT)
        files = ["research/generated/dashboard-capture.json", "research/generated/dashboard-analysis.json",
                 "research/generated/dashboard-replay.json", "scripts/capture-dashboard-for-manuscript.ts",
                 *[row["path"] for row in receipt["captures"]]]
        for name in files:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        verify_capture(self.root)
        path = self.root / receipt["captures"][0]["path"]
        original = path.read_bytes()
        path.write_bytes(original + b"changed")
        with self.assertRaisesRegex(ValueError, "Changed dashboard screenshot"):
            verify_capture(self.root)
        path.write_bytes(original)
        data = self.root / "research/generated/dashboard-analysis.json"
        data.write_text(data.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "Changed dashboard experiment data"):
            verify_capture(self.root)

    def test_real_template_counters_renumber_after_an_inserted_block(self):
        from infrastructure.rendering._pandoc_args import combined_pandoc_args
        from lxml import html
        source = self.root / "counters.md"
        first = '::: {.definition #def:first title="First"}\n\nFirst definition.\n\n::: \n\n$$x=1$$ {#eq:first}\n\n'
        second = '::: {.definition #def:second title="Second"}\n\nSecond definition.\n\n:::\n\n$$y=2$$ {#eq:second}\n\nSee [@def:second] and @eq:second.\n'
        inserted = '::: {.definition #def:inserted}\n\nInserted definition.\n\n:::\n\n$$z=0$$ {#eq:inserted}\n\n'
        for prefix, content, expected in (("before", first + second, 2), ("after", inserted + first + second, 3)):
            source.write_text(content)
            for extension in ("html", "tex", "docx"):
                destination = self.root / f"{prefix}.{extension}"
                args = combined_pandoc_args([self.root], [], edition=extension)
                subprocess.run(["pandoc", str(source), *args, "-o", str(destination)], check=True, capture_output=True)
                marker = f"Definition {expected}"
                if extension == "html":
                    document = html.parse(str(destination))
                    self.assertIn(marker, " ".join(document.getroot().get_element_by_id("def:second").itertext()))
                    self.assertIn(rf"\qquad{{({expected})}}", "".join(document.getroot().get_element_by_id("eq:second").itertext()))
                elif extension == "tex":
                    text = destination.read_text()
                    self.assertIn(marker, text)
                    self.assertEqual(text.count(r"\begin{equation}"), expected)
                    self.assertIn(r"\label{eq:second}", text)
                else:
                    with ZipFile(destination) as archive:
                        document = ET.fromstring(archive.read("word/document.xml"))
                    ns = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}
                    displays = document.findall(".//m:oMathPara", ns)
                    self.assertEqual(len(displays), expected)
                    self.assertTrue("".join(displays[-1].itertext()).endswith(f"({expected})"))
                    self.assertIn(marker, " ".join(document.itertext()))

    def test_image_only_reading_frames_require_matching_source_ink(self):
        from PIL import Image, ImageDraw, ImageChops
        source = self.root / "illustration.png"
        picture = Image.new("RGB", (160, 160), "white")
        draw = ImageDraw.Draw(picture)
        for row in range(8):
            for column in range(8):
                draw.rectangle((column*20,row*20,column*20+19,row*20+19),
                               fill=("#182f3b" if (row+column)%2 else "#176d59"))
        picture.save(source)
        captured = self.root / "image-frame.png"
        picture.save(captured)
        frame = {"viewportWidth":160,"viewportHeight":160,"rectangles":[],
                 "images":[{"source":source.name,"x":0,"y":0,"width":160,"height":160,
                            "imageX":0,"imageY":0,"imageWidth":160,"imageHeight":160}]}
        result = validate_text_pixels(captured,frame,self.root)
        self.assertEqual(result["images"][0]["matchedFraction"],1)
        with self.assertRaisesRegex(ValueError,"bound project root"):
            validate_text_pixels(captured,frame)
        Image.new("RGB",(160,160),"white").save(captured)
        with self.assertRaisesRegex(ValueError,"mismatched image paint"):
            validate_text_pixels(captured,frame,self.root)
        ImageChops.offset(picture,20,0).save(captured)
        with self.assertRaisesRegex(ValueError,"mismatched image paint"):
            validate_text_pixels(captured,frame,self.root)
        frame["images"][0]["imageX"] = 20
        with self.assertRaisesRegex(ValueError,"Invalid reading image bounds"):
            validate_text_pixels(captured,frame,self.root)

    def test_real_metadata_rejects_false_release_and_title_drift(self):
        self.assertEqual(project_metadata()["organization"],"Active Inference Institute")
        for name in ("project.json","docs/manuscript/config.yaml","docs/manuscript/00_abstract.md"):
            destination=self.root/name
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,destination)
        path=self.root/"project.json"
        original=json.loads(path.read_text())
        for key,value in (("organization","Active Inference Lab"),
                          ("manuscriptDoi","10.0000/not-assigned"),
                          ("repository","https://example.org/wrong-repository"),
                          ("title","A mismatched title"),
                          ("manuscriptVersion",original["version"]+".1")):
            path.write_text(json.dumps({**original,key:value}))
            with self.assertRaisesRegex(ValueError,"metadata"):
                project_metadata(self.root)
        path.write_text(json.dumps(original))
        abstract=self.root/"docs/manuscript/00_abstract.md"
        abstract.write_text(abstract.read_text().replace("Zenodo","Elsewhere"))
        with self.assertRaisesRegex(ValueError,"published release statement"):
            project_metadata(self.root)

    def test_release_gate_rejects_missing_visible_text_and_wrong_link(self):
        repository="https://github.com/ActiveInferenceInstitute/active_inference_battleship"
        text="Active Inference Institute. Version 0.5.0. Zenodo DOI."
        require_release_statement(text,{repository},repository,"positive fixture")
        for phrase in ("Institute","Version 0.5.0","Zenodo","DOI"):
            with self.assertRaisesRegex(ValueError,"published-release statement"):
                require_release_statement(text.replace(phrase,""),{repository},repository,"negative fixture")
        with self.assertRaisesRegex(ValueError,"repository link"):
            require_release_statement(text,{"https://example.org/wrong"},repository,"negative link")
        doi=project_metadata()["manuscriptDoi"]
        links={repository,"https://doi.org/"+doi}
        require_release_statement(text+doi,links,repository,"published fixture",doi)
        with self.assertRaisesRegex(ValueError,"manuscript DOI"):
            require_release_statement(text,links,repository,"missing DOI",doi)
        with self.assertRaisesRegex(ValueError,"manuscript DOI"):
            require_release_statement(text+doi,{repository},repository,"missing DOI link",doi)

    def test_render_snapshot_rejects_changed_and_missing_real_inputs(self):
        source = self.root/"render-input.md"
        source.write_text("Original rendering input\n")
        snapshot = {source.name:sha(source)}
        require_input_snapshot(self.root,snapshot)
        source.write_text("Concurrent rendering input edit\n")
        with self.assertRaisesRegex(RuntimeError,"input changed during rendering"):
            require_input_snapshot(self.root,snapshot)
        source.rename(self.root/"preserved-input.md")
        with self.assertRaisesRegex(RuntimeError,"input changed during rendering"):
            require_input_snapshot(self.root,snapshot)

    def test_wrong_summary_rejected(self):
        data = json.loads((ROOT/"research/generated/results.json").read_text())
        data["summaries"][0]["mean"] += .25
        with self.assertRaisesRegex(ValueError,"Incorrect summary"):
            validate_calculations(data)

    def test_wrong_information_rejected(self):
        data = json.loads((ROOT/"research/generated/results.json").read_text())
        data["analytic"][0]["uncertainInformation"] += .01
        with self.assertRaisesRegex(ValueError,"Incorrect analytic score"):
            validate_calculations(data)

    def test_real_docx_reference_controls_table_equation_and_page_fields(self):
        reference = self.root/"reference.docx"
        write_reference(reference)
        source = self.root/"layout.md"
        source.write_text("Lead into the following equation.\n\n$$x=1$$\n\n"
                          "| Catalogue | Policy | Mean | Median | Range | Delta |\n"
                          "|---:|:---|---:|---:|:---|---:|\n"
                          "| 256 | Greedy information | 21.56 | 21 | 18–26 | .06 |\n\n"
                          "Table: Search example. {#tbl:search}\n")
        output = self.root/"layout.docx"
        subprocess.run(["pandoc",str(source),"--reference-doc",str(reference),
                        "--lua-filter",str(ROOT/"docs/manuscript/docx.lua"),"-o",str(output)],
                       check=True,capture_output=True)
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        with ZipFile(output) as archive:
            styles = ET.fromstring(archive.read("word/styles.xml"))
            color = styles.find(".//w:style[@w:styleId='Hyperlink']/w:rPr/w:color",ns)
            self.assertIsNotNone(color)
            self.assertEqual(color.attrib,{f'{{{ns["w"]}}}val':"A61B1B"})
            document = ET.fromstring(archive.read("word/document.xml"))
            widths = [int(c.attrib[f'{{{ns["w"]}}}w'])
                      for c in document.findall(".//w:tblGrid/w:gridCol",ns)]
            self.assertEqual(len(widths),6)
            self.assertGreater(widths[1],2*widths[3])
            self.assertTrue(document.findall(".//w:pStyle[@w:val='EquationLead']",ns))
            footer_parts = [p for p in archive.namelist() if p.startswith("word/footer")]
            self.assertTrue(footer_parts)
            self.assertIn(b"PAGE",archive.read(footer_parts[0]))
        native = self.root/"native"
        native.mkdir()
        result = subprocess.run([os.environ["SOFFICE"],"--headless","--norestore",
            f'-env:UserInstallation={(self.root/"lo-profile").as_uri()}',
            "--convert-to","pdf:writer_pdf_Export","--outdir",str(native),str(output)],
            check=False,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertTrue((native/"layout.pdf").is_file(),result.stdout+result.stderr)

    def test_missing_dossier_link_rejected(self):
        document = self.root/"dossier.md"
        bibliography = self.root/"references.bib"
        bibliography.write_text("Real bibliography file")
        document.write_text("[References](references.bib)")
        self.assertEqual(validate_local_links(document),1)
        document.write_text("[References](scholarship.bib)")
        with self.assertRaisesRegex(ValueError,"Missing local documentation link"):
            validate_local_links(document)

    def test_footer_only_and_empty_reading_pages_rejected(self):
        from reportlab.pdfgen import canvas
        for name,body in (("valid","A complete paragraph in this reading edition."),
                          ("footer-only",""), ("empty","")):
            path=self.root/f"reading-{name}.pdf"
            document=canvas.Canvas(str(path),pagesize=(300,300))
            if body:document.drawString(20,180,body)
            if name!="empty":document.drawString(145,15,"9")
            document.showPage();document.save()
            if name=="valid":self.assertEqual(validate_reading_pages(path),1)
            else:
                with self.assertRaisesRegex(ValueError,"Blank or nearly blank reading page"):
                    validate_reading_pages(path)

    def test_actual_template_excludes_pdf_only_page_boundary(self):
        from infrastructure.rendering import render_docx
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        boundary="```{=latex}\n\\clearpage\n```\n"
        for name,content,expected in (
                ("legacy",boundary,1),
                ("projected","::: {.pdf-only}\n\nPDF_ONLY_SENTINEL\n\n"+boundary+"\n:::\n",0)):
            source=self.root/f"{name}.md"
            source.write_text("Before the figure.\n\n"+content+"\nAfter the boundary.\n")
            output=self.root/f"{name}.docx"
            render_docx(source,output,extra_args=["--lua-filter",str(ROOT/"docs/manuscript/docx.lua")])
            with ZipFile(output) as archive:
                document=ET.fromstring(archive.read("word/document.xml"))
                self.assertEqual(len(document.findall('.//w:br[@w:type="page"]',ns)),expected)
                text=" ".join(t.text or "" for t in document.findall(".//w:t",ns))
                self.assertNotIn("PDF_ONLY_SENTINEL",text)
                self.assertIn("After the boundary.",text)

    def test_real_reader_raster_pair_rejects_incomplete_paint(self):
        directory=ROOT/"research/fixtures/reader-paint"
        fixture=json.loads((directory/"fixture.json").read_text())
        validate_text_pixels(directory/"painted.png",fixture["frame"])
        with self.assertRaisesRegex(ValueError,"Missing text paint"):
            validate_text_pixels(directory/"clipped.png",fixture["frame"])

    def test_paint_coverage_rejects_omitted_and_duplicate_frames(self):
        reading=[{"path":f"output/qa/zoom/{theme}-00.png"} for theme in ("light","dark")]
        captures=[*reading,{"path":"output/qa/zoom/chrome-page-zoom-200.png"}]
        require_paint_coverage(captures,reading,native=True)
        require_paint_coverage(reading,reading,native=False)
        for frames in (reading[:-1],[*reading,reading[0]],[]):
            with self.assertRaisesRegex(ValueError,"reader-paint coverage"):
                require_paint_coverage(captures,frames,native=True)

    def test_revision_must_appear_in_reading_text(self):
        revision = "073f21d5b25c403d1ef0c965dd945bb2287d4de4"
        require_revision(revision[:20]+"\n"+revision[20:],revision,"PDF")
        html = VisibleText()
        html.feed(f'<style>/* {revision} */</style><p>GNN software</p>')
        with self.assertRaisesRegex(ValueError,"Missing visible GNN source revision"):
            require_revision("".join(html.parts),revision,"HTML")

    def test_original_native_hyperlink_color_fails_contrast(self):
        with self.assertRaisesRegex(ValueError,"contrast below"):
            validate_ink((79/255,129/255,189/255))
        self.assertGreaterEqual(validate_ink((166/255,27/255,27/255)),4.5)
        with self.assertRaisesRegex(ValueError,"Unsupported native text color"):
            validate_ink((0,))

    def test_current_guide_count_is_bound_to_the_parsed_bibliography(self):
        from research.editions import require_guide_reference_count
        parsed = subprocess.run(["pandoc", str(ROOT/"docs/manuscript/references.bib"), "-f", "biblatex", "-t", "csljson"],
                                check=True,capture_output=True,text=True)
        expected = len(json.loads(parsed.stdout))
        guide = (ROOT/"docs/publication/MANUSCRIPT.md").read_text()
        require_guide_reference_count(guide, expected)
        stale = guide.replace(f"references.bib`: {expected} ", "references.bib`: 21 ",1)
        self.assertNotEqual(stale,guide)
        with self.assertRaisesRegex(ValueError,"guide bibliography inventory"):
            require_guide_reference_count(stale, expected)
        with self.assertRaisesRegex(ValueError,"guide bibliography inventory"):
            require_guide_reference_count("Missing inventory", expected)

    def test_current_readme_count_is_bound_to_the_parsed_bibliography(self):
        from research.editions import require_readme_reference_count
        parsed = subprocess.run(["pandoc", str(ROOT/"docs/manuscript/references.bib"), "-f", "biblatex", "-t", "csljson"],
                                check=True,capture_output=True,text=True)
        expected = len(json.loads(parsed.stdout))
        readme = (ROOT/"README.md").read_text()
        require_readme_reference_count(readme, expected)
        stale = readme.replace(f"engages {expected} sources", "engages 29 sources", 1)
        self.assertNotEqual(stale, readme)
        with self.assertRaisesRegex(ValueError, "README bibliography inventory"):
            require_readme_reference_count(stale, expected)
        with self.assertRaisesRegex(ValueError, "README bibliography inventory"):
            require_readme_reference_count("Missing inventory", expected)

    def test_contact_and_design_contract_rejects_missing_and_changed_fields(self):
        import yaml
        from research.publication_style import author_contact, validate_design_sources, validate_cover_text
        for name in ("config.yaml", "preamble.md", "web.css"):
            target = self.root/"docs"/"manuscript"/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/"docs"/"manuscript"/name, target)
        design = validate_design_sources(self.root)
        contact = design["contact"]
        validate_cover_text(contact["email"] + " " + contact["orcid"], contact, "fixture")
        with self.assertRaisesRegex(ValueError, "missing email"):
            validate_cover_text(contact["orcid"], contact, "fixture")
        path = self.root/"docs/manuscript/config.yaml"
        original = path.read_text()
        config = yaml.safe_load(original)
        for key, value in (("orcid", "0000-0001-6232-9097"), ("email", "not an address")):
            config["authors"][0][key] = value
            path.write_text(yaml.safe_dump(config))
            with self.assertRaises(ValueError): author_contact(self.root)
            config = yaml.safe_load(original)
        path.write_text(original)
        path = self.root/"docs/manuscript/preamble.md"
        original = path.read_text()
        for bad in (original.replace("margin=18mm", "margin=24mm"),
                    original.replace("urlcolor=BattleshipLink", "urlcolor=blue")):
            path.write_text(bad)
            with self.assertRaises(ValueError): validate_design_sources(self.root)
        path.write_text(original)
        self.assertEqual(validate_design_sources(self.root)["pdfMarginMm"],18)

    def test_real_hyperlink_ink_rejects_blue_and_pure_red(self):
        from reportlab.pdfgen import canvas
        from research.publication_style import validate_pdf_link_ink, LINK_RED
        for name, color in (("good", "#" + LINK_RED), ("blue", "#185A87"), ("faint-red", "#FF0000")):
            path = self.root/f"link-{name}.pdf"
            document = canvas.Canvas(str(path),pagesize=(250,100))
            document.setFillColor(color)
            document.drawString(20,50,"Visible linked text")
            document.linkURL("https://orcid.org/0000-0001-6232-9096",(20,45,140,65),relative=0)
            document.save()
            if name == "good": self.assertEqual(validate_pdf_link_ink(path),1)
            else:
                with self.assertRaisesRegex(ValueError,"Hyperlink ink is not red"):
                    validate_pdf_link_ink(path)

    def test_graphical_generator_inventory_cannot_omit_changed_implementation(self):
        from research.frontmatter import verify_illustrations
        verify_illustrations(ROOT)
        for relative in ("research/frontmatter.py", "research/graphical_abstract.py",
                         "research/generated/frontmatter.json", "research/generated/dashboard-capture.json"):
            target = self.root/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/relative, target)
        path = self.root/"research/generated/frontmatter.json"
        original = json.loads(path.read_text())
        broken = {**original, "generators": {"research/frontmatter.py": original["generatorSha256"]}}
        path.write_text(json.dumps(broken))
        with self.assertRaisesRegex(ValueError, "Incomplete graphical generator inventory"):
            verify_illustrations(self.root)
        path.write_text(json.dumps(original))
        implementation = self.root/"research/graphical_abstract.py"
        implementation.write_text(implementation.read_text() + "\n# Changed implementation\n")
        with self.assertRaisesRegex(ValueError, "Changed graphical abstract generator"):
            verify_illustrations(self.root)

    def test_real_pdf_figure_overflow_rejected(self):
        from reportlab.pdfgen import canvas
        image = ROOT/"docs/manuscript/figures/architecture.png"
        for name,y in [("valid",20),("overflow",-20)]:
            path = self.root/f"{name}.pdf"
            document = canvas.Canvas(str(path),pagesize=(200,200))
            document.drawImage(str(image),20,y,width=100,height=50)
            document.save()
        self.assertEqual(validate_page_geometry(self.root/"valid.pdf"),1)
        with self.assertRaisesRegex(ValueError,"Figure exceeds page bounds"):
            validate_page_geometry(self.root/"overflow.pdf")

    def test_real_pdf_text_all_four_bounds(self):
        from reportlab.pdfgen import canvas
        for name,x,y in [("valid",20,100),("left",-10,100),("right",195,100),
                         ("top",20,205),("bottom",20,-10)]:
            path = self.root/f"text-{name}.pdf"
            document = canvas.Canvas(str(path),pagesize=(200,200))
            document.drawString(x,y,"Deliberately placed text")
            document.save()
            if name=="valid":
                self.assertEqual(validate_page_geometry(path),0)
            else:
                with self.subTest(edge=name):
                    with self.assertRaisesRegex(ValueError,"Text exceeds page bounds"):
                        validate_page_geometry(path)

    def test_modified_source_rejected(self):
        path = self.root/"src/core/math.ts"
        path.write_text(path.read_text()+"\n// deliberately changed input\n")
        with self.assertRaisesRegex(ValueError, "Changed research input"):
            verify_results(self.root)

    def test_missing_case_rejected(self):
        self.mutate(lambda d: d["cases"].pop())
        with self.assertRaisesRegex(ValueError, "Incomplete research cases"):
            verify_results(self.root)

    def test_duplicate_case_rejected(self):
        self.mutate(lambda d: d["cases"].__setitem__(1, d["cases"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate research case"):
            verify_results(self.root)

    def test_repeat_shot_rejected(self):
        def change(data):
            trace = data["cases"][0]["trace"]
            trace[1]["cell"] = trace[0]["cell"]
        self.mutate(change)
        with self.assertRaisesRegex(ValueError, "Repeated research shot"):
            verify_results(self.root)

    def test_unfinished_search_rejected(self):
        def change(data):
            next(s for s in data["cases"][0]["trace"] if s["hit"])["hit"] = False
        self.mutate(change)
        with self.assertRaisesRegex(ValueError, "Incomplete fleet search"):
            verify_results(self.root)

    def test_missing_empty_and_partial_source_inventories_are_rejected(self):
        path = self.root/"research/generated/results.json"
        original = path.read_text()
        for mode in ("missing", "empty", "omitted"):
            with self.subTest(mode=mode):
                data = json.loads(original)
                if mode == "missing":
                    del data["sources"]
                elif mode == "empty":
                    data["sources"] = {}
                else:
                    del data["sources"]["src/core/inference.ts"]
                path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "source inventory"):
                    verify_results(self.root)

    def test_independent_protocol_digest_is_required(self):
        self.mutate(lambda data: data.update(protocolSha256="0"*64))
        with self.assertRaisesRegex(ValueError, "protocol digest"):
            verify_results(self.root)

    def test_new_executable_source_cannot_be_omitted_from_receipt(self):
        (self.root/"src/core/additional.ts").write_text("export const added = true;\n")
        with self.assertRaisesRegex(ValueError, "source inventory"):
            verify_results(self.root)

    def render_fixture(self):
        # Filesystem publication controls use real source/asset copies without
        # asserting that historical scientific receipts have been renewed.
        for relative in render_input_paths(ROOT):
            target = self.root/relative
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/relative, target)
        template = self.root/"template-fixture"
        (template/"infrastructure").mkdir(parents=True, exist_ok=True)
        (template/"infrastructure/theme.css").write_text("p { line-height: 1.4; }\n")
        return template

    def test_render_entrypoint_rejects_stale_strategy_before_output(self):
        template = self.render_fixture()
        path = self.root/"research/generated/strategy-study/preexecution.json"
        freeze = json.loads(path.read_text())
        freeze["sources"] = {}  # Deliberately invalid owned copy, never renewed evidence.
        path.write_text(json.dumps(freeze))
        output = self.root/"output"
        output.mkdir()
        (output/"prior-edition.txt").write_text("preserved prior publication")
        result = subprocess.run([sys.executable, "-B", "-m", "research.manuscript", "render"],
                                cwd=self.root, env={**os.environ, "TEMPLATE_ROOT": str(template),
                                                   "PYTHONPATH": str(self.root)},
                                capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Incomplete strategy source inventory", result.stderr)
        self.assertEqual((output/"prior-edition.txt").read_text(), "preserved prior publication")
        self.assertFalse((output/"render-receipt.json").exists())

    def test_render_publication_rejects_every_changed_validated_dependency(self):
        template = self.render_fixture()
        published = self.root/"output"
        published.mkdir()
        (published/"prior.txt").write_text("prior edition")
        relatives = ("research/protocol.json", "research/generated/results.json",
                     "src/core/inference.ts", "src/generated/model.json",
                     "research/strategy-protocol.json", "research/strategy-cases.json",
                     "research/generated/strategy-study/pilot.json",
                     "research/generated/strategy-study/preexecution.json",
                     "research/generated/strategy-study/results.json",
                     "research/generated/strategy-study/analysis.json",
                     "models/gnn.pin.json", ".github/GNN.md",
                     "docs/manuscript/variables.json", "docs/manuscript/figures/manifest.json")
        for changed in [*(self.root/name for name in relatives), template/"infrastructure/theme.css"]:
            with self.subTest(path=changed):
                expected = {name: sha(self.root/name) for name in render_input_paths(self.root)}
                template_expected = {"infrastructure/theme.css": sha(template/"infrastructure/theme.css")}
                original = changed.read_bytes()
                try:
                    with self.assertRaises(RuntimeError):
                        with staged_render_output(self.root, expected, template, template_expected) as output:
                            (output/"render-receipt.json").write_text('{"fixture":"not a rendered edition"}')
                            changed.write_bytes(original+b"\nchanged fixture input\n")
                    self.assertEqual((published/"prior.txt").read_text(), "prior edition")
                    self.assertFalse((published/"render-receipt.json").exists())
                finally:
                    changed.write_bytes(original)

    def test_render_publication_rejects_inventory_additions_and_restored_bytes(self):
        template = self.render_fixture()
        for restore in (False, True):
            expected = {name: sha(self.root/name) for name in render_input_paths(self.root)}
            template_expected = {"infrastructure/theme.css": sha(template/"infrastructure/theme.css")}
            changed = self.root/("research/protocol.json" if restore else "docs/manuscript/99_added.md")
            original = changed.read_bytes() if restore else None
            with self.subTest(restore=restore), self.assertRaises(RuntimeError):
                with staged_render_output(self.root, expected, template, template_expected) as output:
                    (output/"render-receipt.json").write_text('{"fixture":"must not publish"}')
                    changed.write_text("changed fixture")
                    if original is not None:
                        changed.write_bytes(original)
            if original is None:
                changed.unlink()
            self.assertFalse((self.root/"output").exists())

    def test_render_publication_exchanges_and_preserves_previous_generations(self):
        template = self.render_fixture()
        published = self.root/"output"
        published.mkdir()
        (published/"prior.txt").write_text("prior edition")
        for generation in ("first", "second"):
            expected = {name: sha(self.root/name) for name in render_input_paths(self.root)}
            template_expected = {"infrastructure/theme.css": sha(template/"infrastructure/theme.css")}
            with staged_render_output(self.root, expected, template, template_expected) as output:
                (output/"render-receipt.json").write_text(json.dumps({"fixture": generation}))
                (output/"generation.txt").write_text(generation)
            self.assertEqual((published/"generation.txt").read_text(), generation)
        preserved = list((self.root/".cache").glob("preserved-*"))
        self.assertEqual(len(preserved), 2)
        self.assertTrue(any((path/"prior.txt").is_file() for path in preserved))
        self.assertTrue(any((path/"generation.txt").is_file() and
                            (path/"generation.txt").read_text() == "first" for path in preserved))

    def test_publication_lock_is_released_when_its_process_terminates(self):
        template = self.render_fixture()
        cache = self.root/".cache"
        cache.mkdir()
        lock = cache/"manuscript-publication.lock"
        child = subprocess.Popen(
            [sys.executable, "-B", "-c",
             "import fcntl,sys,time; held=open(sys.argv[1],'a+b'); "
             "fcntl.flock(held,fcntl.LOCK_EX); print('locked',flush=True); time.sleep(20)",
             str(lock)], stdout=subprocess.PIPE, text=True)
        try:
            self.assertTrue(select.select([child.stdout], [], [], 5)[0])
            self.assertEqual(child.stdout.readline().strip(), "locked")
            child.terminate()
            child.wait(timeout=5)
            expected = {name: sha(self.root/name) for name in render_input_paths(self.root)}
            template_expected = {"infrastructure/theme.css": sha(template/"infrastructure/theme.css")}
            with staged_render_output(self.root, expected, template, template_expected) as output:
                (output/"render-receipt.json").write_text('{"fixture":"lock release only"}')
            self.assertTrue((self.root/"output/render-receipt.json").is_file())
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=5)
            child.stdout.close()


if __name__ == "__main__":
    unittest.main()

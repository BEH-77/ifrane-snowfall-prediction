"""Check saved analysis outputs, typesetting, and an optional independent replay."""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from pypdf import PdfReader

from build_paper import SOURCE, roman
from paper.editable_source.paper_content import load_content


ROOT = Path(__file__).resolve().parent
AUDIT = Path("results/metrics/data_audit.json")
SUPPLEMENTARY_TABLES = {
    Path("results/tables") / f"{table}.csv"
    for table in ("dgm_city_snow", "station_agreement", "station_hourly_pairs")
}


def normalize(text):
    return " ".join(text.split())


def verify(analysis, pdf, replay, *, grid_only=False):
    source = (SOURCE / "manuscript.md").read_text(encoding="utf-8")
    facts, tables = load_content(analysis)
    reader = PdfReader(pdf, strict=True)
    extracted = normalize(" ".join(page.extract_text() for page in reader.pages))
    assert "Probabilistic Modeling and Machine Learning for Snowfall Prediction in Ifrane, Morocco" in extracted
    assert "Dr. Lahcen Laayouni" in extracted
    assert not any(marker in extracted for marker in ("{{", "[[", "[@", "TODO", "�")), "Unresolved content in PDF"
    for field in re.findall(r"\{\{([a-z0-9_]+)\}\}", source):
        assert normalize(str(facts[field])) in extracted, f"Expected paper fact absent: {field}"

    figures = re.findall(r"\[\[figure\|([^|]+)\|", source)
    declared_tables = re.findall(r"\[\[table\|([^|]+)\|", source)
    for i, name in enumerate(figures, 1):
        assert f"Fig. {i}." in extracted, f"Figure {i} missing"
        standalone = analysis / "results" / "figures" / f"{name}.pdf"
        assert len(PdfReader(standalone, strict=True).pages) == 1, f"{name} is missing or invalid"
    for i, name in enumerate(declared_tables, 1):
        assert f"TABLE {roman(i)}." in extracted, f"Table {name} missing"
        for row in tables[name][0][1:]:
            row_text = normalize(" ".join(map(str, row)))
            assert row_text in extracted, f"Row missing from {name}: {row_text}"
    for i in range(1, source.count("[[equation|") + 1):
        assert f"({i})" in extracted
    ref_sources = (SOURCE / "references.tsv").read_text(encoding="utf-8").splitlines()
    target_links = {line.split("\t")[-1] for line in ref_sources}
    pdf_links = set()
    for page in reader.pages:
        assert abs(float(page.mediabox.width) - 595.276) < .1
        assert abs(float(page.mediabox.height) - 841.890) < .1
        for reference in page.get("/Annots", []):
            action = reference.get_object().get("/A", {})
            if url := action.get("/URI"):
                pdf_links.add(str(url))
    assert pdf_links == target_links, "Missing or extra reference target"

    word_boxes = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"])
    pages = ElementTree.fromstring(word_boxes).findall(".//{*}page")
    assert len(pages) == len(reader.pages)
    for page in pages:
        for word in page.findall("{*}word"):
            x1, x2, y1, y2 = (float(word.attrib[k]) for k in ("xMin", "xMax", "yMin", "yMax"))
            assert 30 <= x1 < x2 <= 566 and 35 <= y1 < y2 <= 830, f"Text outside print bounds: {word.text}"
    with tempfile.TemporaryDirectory() as temp:
        prefix = Path(temp) / "page"
        subprocess.run(["pdftoppm", "-r", "90", "-png", str(pdf), str(prefix)], check=True)
        assert len(list(Path(temp).glob("page-*.png"))) == len(reader.pages)
    print(f"{len(reader.pages)} A4 pages rendered; {len(figures)} figures, "
          f"{len(declared_tables)} tables, and {len(pdf_links)} reference targets checked.")

    if replay is not None:
        compare_replay(analysis, replay, grid_only=grid_only)


def compare_replay(analysis, replay, *, grid_only=False):
    saved = list((analysis / "data" / "processed").rglob("*.csv"))
    for pattern in ("*.csv", "*.json", "*.pkl"):
        saved.extend((analysis / "results").rglob(pattern))
    paths = {path.relative_to(analysis) for path in saved}
    if grid_only:
        paths -= SUPPLEMENTARY_TABLES | {AUDIT}
        expected = json.loads((analysis / AUDIT).read_text())
        expected.pop("supplementary", None)
        expected["files"] = {"grid": expected["files"]["grid"]}
        actual = json.loads((replay / AUDIT).read_text())
        assert expected == actual, f"Replay differs: {AUDIT} (grid-only audit)"
    for relative in sorted(paths):
        assert (analysis / relative).read_bytes() == (replay / relative).read_bytes(), f"Replay differs: {relative}"
    detail = " and matches the grid-only audit" if grid_only else ""
    print(f"Independent replay matches {len(paths)} numerical and model files byte for byte{detail}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, default=ROOT)
    parser.add_argument("--pdf", type=Path, default=ROOT / "paper" / "FINAL_PAPER.pdf")
    parser.add_argument("--replay", type=Path, help="Compare results against an independent run")
    parser.add_argument("--grid-only", action="store_true", help="Compare a grid-only replay without supplementary outputs")
    args = parser.parse_args()
    if args.grid_only and args.replay is None:
        parser.error("--grid-only requires --replay")
    verify(args.analysis, args.pdf, args.replay, grid_only=args.grid_only)

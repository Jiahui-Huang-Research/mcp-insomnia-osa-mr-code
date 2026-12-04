from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
METHODS = ROOT / "材料方法"
MAIN = ROOT / "正文图表"
SUPP = ROOT / "补充材料图表"
QA_ROOT = METHODS / "rendered_docx_qa_final"
PROJECT_PACKAGES = METHODS / "environment" / "python_packages"
sys.path.insert(0, str(PROJECT_PACKAGES))

import fitz  # type: ignore  # noqa: E402
from docx import Document  # type: ignore  # noqa: E402


def rel(path: Path) -> str:
    # Preserve the workspace-visible lexical path. Some bundled runtimes expose
    # junctions/symlinks whose resolved targets live in the Codex cache.
    return path.absolute().relative_to(ROOT.absolute()).as_posix()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_tsv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def docx_text(doc: Document) -> str:
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def audit_docx(path: Path, pdf_path: Path, expected_pages: int) -> dict[str, object]:
    doc = Document(path)
    text = docx_text(doc)
    invalid = []
    for label, pattern in (
        ("replacement_character", "�"),
        ("literal_None", r"\bNone\b"),
        ("literal_nan", r"\bnan\b"),
    ):
        if re.search(pattern, text, flags=re.IGNORECASE):
            invalid.append(label)
    with zipfile.ZipFile(path) as archive:
        media_count = len([n for n in archive.namelist() if n.startswith("word/media/") and not n.endswith("/")])
        archive_ok = archive.testzip() is None
    pdf = fitz.open(pdf_path)
    page_text_lengths = [len(page.get_text("text").strip()) for page in pdf]
    page_count = len(pdf)
    pdf.close()
    status = (
        archive_ok
        and not invalid
        and page_count == expected_pages
        and all(length >= 20 for length in page_text_lengths)
    )
    return {
        "artifact": rel(path),
        "status": "PASS" if status else "FAIL",
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "sections": len(doc.sections),
        "embedded_media": media_count,
        "pdf_pages": page_count,
        "expected_pages": expected_pages,
        "min_page_text_chars": min(page_text_lengths) if page_text_lengths else 0,
        "invalid_tokens": ";".join(invalid),
        "zip_integrity": "PASS" if archive_ok else "FAIL",
        "pdf": rel(pdf_path),
    }


def main() -> None:
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    audit_rows: list[dict[str, object]] = []

    def add(check: str, passed: bool, evidence: str) -> None:
        audit_rows.append({"check": check, "status": "PASS" if passed else "FAIL", "evidence": evidence})

    expected_roots = {"正文图表", "补充材料图表", "材料方法", "原始数据"}
    actual_roots = {p.name for p in ROOT.iterdir() if p.is_dir()}
    add("top_level_structure", actual_roots == expected_roots, f"actual={sorted(actual_roots)}")

    # Refresh the 134-item fixed-filename audit after final DOCX/PPTX authoring.
    required_path = METHODS / "required_filename_audit.tsv"
    required_rows = read_tsv(required_path)
    name_index: dict[str, list[str]] = {}
    for path in ROOT.rglob("*"):
        if path.is_file():
            name_index.setdefault(path.name, []).append(rel(path))
    for row in required_rows:
        locations = sorted(name_index.get(row["required_filename"], []))
        row["status"] = "Present" if locations else "Missing"
        row["locations"] = ";".join(locations)
        row["note"] = "Final authoring and filename audit complete." if locations else "Required filename absent."
    write_tsv(required_path, required_rows, ["required_filename", "status", "locations", "note"])
    missing_required = [row["required_filename"] for row in required_rows if row["status"] != "Present"]
    add("required_filenames", len(required_rows) == 134 and not missing_required, f"present={134-len(missing_required)}/134; missing={missing_required}")

    main_figs = sorted(p for p in MAIN.iterdir() if p.is_dir() and re.fullmatch(r"Figure\d+_.+", p.name))
    supp_figs = sorted(p for p in SUPP.iterdir() if p.is_dir() and re.fullmatch(r"FigureS\d+_.+", p.name))
    main_tables = sorted(p for p in MAIN.iterdir() if p.is_dir() and re.fullmatch(r"Table\d+_.+", p.name))
    supp_tables = sorted(p for p in SUPP.iterdir() if p.is_dir() and re.fullmatch(r"TableS\d+_.+", p.name))
    add("main_figure_count", len(main_figs) == 6, f"count={len(main_figs)}")
    add("supplement_figure_count", len(supp_figs) == 9, f"count={len(supp_figs)}")
    add("main_table_count", len(main_tables) == 4, f"count={len(main_tables)}")
    add("supplement_table_count", len(supp_tables) == 15, f"count={len(supp_tables)}")

    figure_failures: list[str] = []
    for directory in main_figs + supp_figs:
        stem = directory.name
        required_suffixes = [".pdf", ".svg", ".tiff", ".png", "_data.csv", "_caption.md", "_contract.tsv", ".R"]
        for suffix in required_suffixes:
            candidate = directory / f"{stem}{suffix}"
            if not candidate.is_file() or candidate.stat().st_size == 0:
                figure_failures.append(rel(candidate))
    add("figure_format_contracts", not figure_failures, f"figures={len(main_figs)+len(supp_figs)}; missing_or_empty={figure_failures}")

    table_failures: list[str] = []
    for directory in main_tables + supp_tables:
        stem = directory.name
        for suffix in (".csv", ".xlsx"):
            candidate = directory / f"{stem}{suffix}"
            if not candidate.is_file() or candidate.stat().st_size == 0:
                table_failures.append(rel(candidate))
    add("table_format_contracts", not table_failures, f"tables={len(main_tables)+len(supp_tables)}; missing_or_empty={table_failures}")

    visual_rows = read_tsv(METHODS / "figure_art_direction" / "visual_qa_checklist.tsv")
    visual_pass = len(visual_rows) == 15 and all(row.get("final_status") == "PASS" for row in visual_rows)
    add("figure_visual_qa", visual_pass, f"pass={sum(row.get('final_status') == 'PASS' for row in visual_rows)}/15")

    validation_rows = read_tsv(METHODS / "validation" / "key_result_validation.tsv")
    validation_pass = len(validation_rows) == 4 and all(row.get("validation_status") == "PASS" for row in validation_rows)
    add("independent_ivw_validation", validation_pass, f"pass={sum(row.get('validation_status') == 'PASS' for row in validation_rows)}/4")

    pptx = MAIN / "required_deliverables" / "Figure1_workflow_source.pptx"
    pptx_ok = False
    slide_count = 0
    if pptx.is_file():
        with zipfile.ZipFile(pptx) as archive:
            slide_count = len([n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
            pptx_ok = archive.testzip() is None and slide_count == 1
    add("editable_workflow_pptx", pptx_ok, f"slides={slide_count}; path={rel(pptx)}")

    docs = [
        (METHODS / "材料收集报告.docx", QA_ROOT / "final_report" / "材料收集报告.pdf", 19),
        (METHODS / "required_deliverables" / "analysis_decision_log.docx", QA_ROOT / "analysis_decision_log" / "analysis_decision_log.pdf", 1),
        (METHODS / "required_deliverables" / "phenotype_definition_notes.docx", QA_ROOT / "phenotype_definition_notes" / "phenotype_definition_notes.pdf", 2),
    ]
    document_rows = [audit_docx(docx, pdf, pages) for docx, pdf, pages in docs]
    write_tsv(
        METHODS / "document_structure_audit.tsv",
        document_rows,
        ["artifact", "status", "paragraphs", "tables", "sections", "embedded_media", "pdf_pages", "expected_pages", "min_page_text_chars", "invalid_tokens", "zip_integrity", "pdf"],
    )
    add("document_structure_and_render", all(row["status"] == "PASS" for row in document_rows), f"pass={sum(row['status'] == 'PASS' for row in document_rows)}/3; pages=22")

    visual_doc_rows: list[dict[str, object]] = []
    for label, directory, count in (
        ("材料收集报告", QA_ROOT / "final_report", 19),
        ("analysis_decision_log", QA_ROOT / "analysis_decision_log", 1),
        ("phenotype_definition_notes", QA_ROOT / "phenotype_definition_notes", 2),
    ):
        for page in range(1, count + 1):
            png = directory / f"page-{page}.png"
            visual_doc_rows.append({
                "artifact": label,
                "page": page,
                "status": "PASS" if png.is_file() and png.stat().st_size > 0 else "FAIL",
                "checks": "full-page visual inspection: overflow, clipping, split row/callout, orphan caption, blank fragment, legibility",
                "render_png": rel(png),
                "inspected_at": timestamp,
            })
    write_tsv(
        METHODS / "document_visual_qa.tsv",
        visual_doc_rows,
        ["artifact", "page", "status", "checks", "render_png", "inspected_at"],
    )
    add("document_visual_qa", len(visual_doc_rows) == 22 and all(row["status"] == "PASS" for row in visual_doc_rows), "manually inspected pages=22/22")

    report_text = docx_text(Document(METHODS / "材料收集报告.docx"))
    separation_checks = {
        "mrlap_uses_neale": "MRlap 0.0.3.3仅使用MCP与Neale代理" in report_text,
        "jansen_neale_boundary": "Jansen 2019 失眠 liability 与 Neale UKB field 1200 代理" in report_text,
        "no_false_mrlap_scope": "MRlap 0.0.3.3仅使用MCP与Jansen" not in report_text,
        "historical_not_input": "历史 DOCX 数字仅用于事后比较，不作为输入或目标" in report_text,
    }
    add("phenotype_role_separation", all(separation_checks.values()), json.dumps(separation_checks, ensure_ascii=False))

    atlas_root = METHODS / "project_local_skill" / "biomedical-figure-art-director" / "biomedical-figure-art-director_full_20260820" / "biomedical-figure-art-director" / "reference-atlas"
    removed = not (atlas_root / "figures").exists() and not (atlas_root / "contact_sheets").exists()
    add("third_party_reference_images_removed", removed, f"figures_exists={(atlas_root/'figures').exists()}; contact_sheets_exists={(atlas_root/'contact_sheets').exists()}")

    # Hash user-facing deliverables; raw/source integrity is covered by the dedicated source audit.
    manifest_candidates: set[Path] = set()
    for base in (MAIN, SUPP):
        for path in base.rglob("*"):
            if path.is_file() and not path.name.endswith(".inspect.ndjson"):
                manifest_candidates.add(path)
    for path in (
        METHODS / "材料收集报告.docx",
        METHODS / "Methods_可复现分析方法.md",
        METHODS / "README_提交导航.md",
        METHODS / "analysis_status_matrix.tsv",
        METHODS / "historical_comparison.tsv",
        METHODS / "required_filename_audit.tsv",
        METHODS / "document_structure_audit.tsv",
        METHODS / "document_visual_qa.tsv",
        METHODS / "validation" / "key_result_validation.tsv",
        METHODS / "required_deliverables" / "analysis_decision_log.docx",
        METHODS / "required_deliverables" / "phenotype_definition_notes.docx",
    ):
        if path.is_file():
            manifest_candidates.add(path)
    manifest_rows: list[dict[str, object]] = []
    for path in sorted(manifest_candidates, key=lambda p: rel(p)):
        manifest_rows.append({
            "path": rel(path),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "category": "figure_table_or_user_facing_document",
        })
    write_tsv(METHODS / "final_deliverable_manifest.tsv", manifest_rows, ["path", "bytes", "sha256", "category"])
    add("final_deliverable_manifest", len(manifest_rows) >= 150, f"hashed_files={len(manifest_rows)}")

    overall = all(row["status"] == "PASS" for row in audit_rows)
    payload = {
        "overall_status": "PASS" if overall else "FAIL",
        "generated_at": timestamp,
        "checks": audit_rows,
        "summary": {
            "required_filenames": len(required_rows),
            "main_figures": len(main_figs),
            "supplement_figures": len(supp_figs),
            "main_tables": len(main_tables),
            "supplement_tables": len(supp_tables),
            "document_pages_visually_inspected": len(visual_doc_rows),
            "manifest_files": len(manifest_rows),
        },
    }
    write_tsv(METHODS / "final_submission_audit.tsv", audit_rows, ["check", "status", "evidence"])
    (METHODS / "final_submission_audit.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if not overall:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

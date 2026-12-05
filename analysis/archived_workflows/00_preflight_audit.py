from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from docx import Document


ROOT = Path(r"C:\Users\USERNAME\Desktop\方案2提交材料--8.23")
PREFLIGHT = ROOT / "材料方法" / "preflight"
SOURCE_MANIFESTS = ROOT / "原始数据" / "source_manifests"
SKILL_DIR = ROOT / "材料方法" / "project_local_skill" / "biomedical-figure-art-director"
ZIP_PATH = Path(r"C:\Users\USERNAME\Desktop\biomedical-figure-art-director_full_20260820.zip")
REQUEST_PATH = Path(
    r"C:\Users\USERNAME\.codex\attachments\42e63bcb-edcb-4438-8547-ac85c15ffd43\pasted-text.txt"
)
DOCX_PATHS = [
    Path(r"C:\Users\USERNAME\Desktop\方案2项目书.docx"),
    Path(r"C:\Users\USERNAME\Desktop\方案二研究分析报告.docx"),
    Path(r"C:\Users\USERNAME\Desktop\方案二修改报告.docx"),
    Path(r"C:\Users\USERNAME\Desktop\方案二修改报告2.docx"),
    Path(r"C:\Users\USERNAME\Desktop\方案2需求.docx"),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def write_tsv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def docx_text_and_inventory(path: Path) -> tuple[str, dict[str, object]]:
    document = Document(path)
    blocks: list[str] = []
    nonempty_paragraphs = 0
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            nonempty_paragraphs += 1
            blocks.append(text)
    table_rows = 0
    for table_index, table in enumerate(document.tables, start=1):
        blocks.append(f"\n[TABLE {table_index}]")
        for row in table.rows:
            values = [cell.text.replace("\r", " ").replace("\n", " | ").strip() for cell in row.cells]
            blocks.append("\t".join(values))
            table_rows += 1
    core = document.core_properties
    inventory = {
        "source_path": str(path),
        "filename": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "paragraph_count": len(document.paragraphs),
        "nonempty_paragraph_count": nonempty_paragraphs,
        "table_count": len(document.tables),
        "table_row_count": table_rows,
        "section_count": len(document.sections),
        "title_property": core.title or "",
        "subject_property": core.subject or "",
        "author_property": core.author or "",
        "last_modified_by_property": core.last_modified_by or "",
        "created_property": core.created.isoformat() if core.created else "",
        "modified_property": core.modified.isoformat() if core.modified else "",
    }
    return "\n".join(blocks), inventory


def main() -> None:
    for path in (PREFLIGHT, SOURCE_MANIFESTS, SKILL_DIR.parent):
        path.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    source_rows: list[dict[str, object]] = []
    for path in [*DOCX_PATHS, ZIP_PATH, REQUEST_PATH]:
        stat = path.stat()
        source_rows.append(
            {
                "source_path": str(path),
                "filename": path.name,
                "bytes": stat.st_size,
                "modified_local": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds"),
                "sha256_local_tracking": sha256(path),
                "access_mode": "read-only",
                "audited_at": now,
            }
        )
    write_tsv(
        SOURCE_MANIFESTS / "source_file_manifest.tsv",
        source_rows,
        ["source_path", "filename", "bytes", "modified_local", "sha256_local_tracking", "access_mode", "audited_at"],
    )

    request_copy = PREFLIGHT / "user_request_verbatim.txt"
    shutil.copyfile(REQUEST_PATH, request_copy)

    doc_rows: list[dict[str, object]] = []
    for path in DOCX_PATHS:
        text, inventory = docx_text_and_inventory(path)
        (PREFLIGHT / f"{path.stem}_extracted.txt").write_text(text, encoding="utf-8-sig")
        doc_rows.append(inventory)
    write_tsv(
        PREFLIGHT / "docx_inventory.tsv",
        doc_rows,
        [
            "source_path",
            "filename",
            "bytes",
            "sha256",
            "paragraph_count",
            "nonempty_paragraph_count",
            "table_count",
            "table_row_count",
            "section_count",
            "title_property",
            "subject_property",
            "author_property",
            "last_modified_by_property",
            "created_property",
            "modified_property",
        ],
    )

    zip_rows: list[dict[str, object]] = []
    with zipfile.ZipFile(ZIP_PATH) as archive:
        failed_member = archive.testzip()
        for info in archive.infolist():
            zip_rows.append(
                {
                    "member": info.filename,
                    "is_dir": info.is_dir(),
                    "uncompressed_bytes": info.file_size,
                    "compressed_bytes": info.compress_size,
                    "crc32": f"{info.CRC:08X}",
                    "compression": info.compress_type,
                }
            )
        if failed_member is not None:
            raise RuntimeError(f"ZIP CRC failure: {failed_member}")
        if SKILL_DIR.exists():
            shutil.rmtree(SKILL_DIR)
        SKILL_DIR.mkdir(parents=True, exist_ok=True)
        archive.extractall(SKILL_DIR)

    write_tsv(
        PREFLIGHT / "biomedical_figure_skill_zip_manifest.tsv",
        zip_rows,
        ["member", "is_dir", "uncompressed_bytes", "compressed_bytes", "crc32", "compression"],
    )
    zip_summary = {
        "zip_path": str(ZIP_PATH),
        "bytes": ZIP_PATH.stat().st_size,
        "sha256_local_tracking": sha256(ZIP_PATH),
        "zip_crc_test": "PASS",
        "member_count": len(zip_rows),
        "extracted_project_local_path": str(SKILL_DIR),
        "native_codex_skill_available": False,
        "execution_mode": "project-local skill protocol mode",
        "audited_at": now,
        "python": sys.version,
    }
    (PREFLIGHT / "biomedical_figure_skill_zip_audit.json").write_text(
        json.dumps(zip_summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(zip_summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

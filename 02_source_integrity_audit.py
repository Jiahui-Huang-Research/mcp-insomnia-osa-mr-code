from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(r"C:\Users\USERNAME\Desktop\方案2提交材料--8.23")
RAW = ROOT / "原始数据" / "00_source_data"
LDREF = ROOT / "原始数据" / "06_ldsc" / "reference"
META = ROOT / "原始数据" / "01_source_metadata"
QC = ROOT / "原始数据" / "02_qc"


def timestamp() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def split_header(text: str) -> tuple[str, int]:
    if "\t" in text:
        return "TAB", len(text.rstrip("\r\n").split("\t"))
    if "," in text:
        return "COMMA", len(text.rstrip("\r\n").split(","))
    return "WHITESPACE_OR_OTHER", len(text.rstrip("\r\n").split())


def audit_text_stream(path: Path, compressed: bool) -> dict[str, object]:
    opener = gzip.open if compressed else open
    raw_rows = 0
    uncompressed_bytes = 0
    first_line = ""
    last_newline = True
    with opener(path, "rb") as handle:
        while True:
            chunk = handle.read(8 * 1024 * 1024)
            if not chunk:
                break
            if not first_line:
                first_line = chunk.splitlines()[0].decode("utf-8", errors="replace")
            raw_rows += chunk.count(b"\n")
            uncompressed_bytes += len(chunk)
            last_newline = chunk.endswith(b"\n")
    if uncompressed_bytes and not last_newline:
        raw_rows += 1
    delimiter, columns = split_header(first_line)
    return {
        "archive_stream_status": "PASS" if compressed else "NOT_APPLICABLE",
        "uncompressed_bytes": uncompressed_bytes,
        "line_count_including_header": raw_rows,
        "data_row_count": max(raw_rows - 1, 0),
        "header_preview": first_line[:2000],
        "delimiter": delimiter,
        "header_field_count": columns,
    }


def audit_json(path: Path) -> dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        obj = json.load(handle)
    if isinstance(obj, dict):
        count = len(obj)
        structure = "object"
        preview = ",".join(list(obj.keys())[:30])
    elif isinstance(obj, list):
        count = len(obj)
        structure = "array"
        preview = str(obj[0])[:1000] if obj else ""
    else:
        count = 1
        structure = type(obj).__name__
        preview = str(obj)[:1000]
    return {
        "archive_stream_status": "NOT_APPLICABLE",
        "uncompressed_bytes": path.stat().st_size,
        "line_count_including_header": "",
        "data_row_count": count,
        "header_preview": preview,
        "delimiter": f"JSON_{structure}",
        "header_field_count": count if structure == "object" else "",
    }


def audit_zip(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        members = archive.infolist()
        first = members[0].filename if members else ""
        uncompressed = sum(i.file_size for i in members)
    if bad:
        raise RuntimeError(f"ZIP CRC failure in {path}: {bad}")
    return {
        "archive_stream_status": "PASS",
        "uncompressed_bytes": uncompressed,
        "line_count_including_header": "",
        "data_row_count": len(members),
        "header_preview": first,
        "delimiter": "ZIP_MEMBERS",
        "header_field_count": "",
    }


def write_tsv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def audit_one(path: Path, source_class: str) -> dict[str, object]:
    print(f"AUDIT_START\t{path}", flush=True)
    suffix = path.suffix.lower()
    if suffix == ".zip":
        details = audit_zip(path)
        format_name = "zip"
    elif suffix in {".gz", ".bgz"}:
        details = audit_text_stream(path, compressed=True)
        format_name = suffix.lstrip(".")
    elif suffix == ".json":
        details = audit_json(path)
        format_name = "json"
    elif suffix in {".tsv", ".txt", ".snplist", ".md", ".csv", ""} or ".l2." in path.name:
        details = audit_text_stream(path, compressed=False)
        format_name = suffix.lstrip(".") or "text"
    else:
        details = {
            "archive_stream_status": "NOT_APPLICABLE",
            "uncompressed_bytes": path.stat().st_size,
            "line_count_including_header": "",
            "data_row_count": "",
            "header_preview": "",
            "delimiter": "BINARY_OR_OTHER",
            "header_field_count": "",
        }
        format_name = suffix.lstrip(".")
    digest = sha256(path)
    row = {
        "source_class": source_class,
        "file_name": path.name,
        "relative_path": str(path.relative_to(ROOT)),
        "absolute_path": str(path),
        "file_format": format_name,
        "observed_bytes": path.stat().st_size,
        "sha256_local_tracking": digest,
        "hash_type_note": "Current local tracking SHA-256; not an official checksum unless separately documented.",
        "existence_status": "PASS",
        "archive_stream_status": details["archive_stream_status"],
        "uncompressed_bytes": details["uncompressed_bytes"],
        "line_count_including_header": details["line_count_including_header"],
        "original_data_rows": details["data_row_count"],
        "header_preview": details["header_preview"],
        "delimiter": details["delimiter"],
        "header_field_count": details["header_field_count"],
        "audited_at": timestamp(),
        "python_version": sys.version.split()[0],
    }
    print(f"AUDIT_DONE\t{path.name}\t{row['observed_bytes']}\t{digest}", flush=True)
    return row


def main() -> None:
    META.mkdir(parents=True, exist_ok=True)
    QC.mkdir(parents=True, exist_ok=True)
    paths: list[tuple[Path, str]] = []
    paths.extend((p, "bottom-level project source") for p in sorted(RAW.rglob("*")) if p.is_file())
    paths.extend((p, "LDSC reference") for p in sorted(LDREF.rglob("*")) if p.is_file())
    rows: list[dict[str, object]] = []
    failures: list[dict[str, str]] = []
    for path, source_class in paths:
        try:
            rows.append(audit_one(path, source_class))
        except Exception as exc:
            failures.append(
                {
                    "task": "source_integrity_audit",
                    "datetime": timestamp(),
                    "required_input": str(path),
                    "available_input": str(path),
                    "attempted_method": "SHA-256 plus full archive/text stream validation",
                    "error": repr(exc),
                    "alternative_attempted": "None; integrity failure must not be bypassed.",
                    "why_alternative_not_equivalent": "A partial read cannot validate CRC/full readability.",
                    "status": "Partial",
                    "impact": "Affected source is blocked from downstream analysis.",
                }
            )
            print(f"AUDIT_FAIL\t{path}\t{exc!r}", flush=True)
    fields = [
        "source_class",
        "file_name",
        "relative_path",
        "absolute_path",
        "file_format",
        "observed_bytes",
        "sha256_local_tracking",
        "hash_type_note",
        "existence_status",
        "archive_stream_status",
        "uncompressed_bytes",
        "line_count_including_header",
        "original_data_rows",
        "header_preview",
        "delimiter",
        "header_field_count",
        "audited_at",
        "python_version",
    ]
    write_tsv(QC / "file_integrity_qc_v2_checked.tsv", rows, fields)
    write_tsv(
        META / "download_manifest.tsv",
        [
            {
                "file_name": r["file_name"],
                "relative_path": r["relative_path"],
                "source_access_mode": "Copied from an existing local read-only source; no network re-download in this step",
                "observed_bytes": r["observed_bytes"],
                "sha256_local_tracking": r["sha256_local_tracking"],
                "archive_status": r["archive_stream_status"],
                "audited_at": r["audited_at"],
            }
            for r in rows
        ],
        ["file_name", "relative_path", "source_access_mode", "observed_bytes", "sha256_local_tracking", "archive_status", "audited_at"],
    )
    write_tsv(
        ROOT / "材料方法" / "preflight" / "source_integrity_failures.tsv",
        failures,
        [
            "task",
            "datetime",
            "required_input",
            "available_input",
            "attempted_method",
            "error",
            "alternative_attempted",
            "why_alternative_not_equivalent",
            "status",
            "impact",
        ],
    )
    summary = {
        "audited_files": len(rows),
        "failed_files": len(failures),
        "total_observed_bytes": sum(int(r["observed_bytes"]) for r in rows),
        "generated_at": timestamp(),
    }
    (QC / "file_integrity_qc_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()

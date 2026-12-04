from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "原始数据" / "01_source_metadata" / "live_api_cache"
AUDIT = ROOT / "原始数据" / "01_source_metadata" / "live_api_audit.tsv"
ACCESSIONS = ["GCST008512", "GCST007988", "GCST004446", "GCST004426", "GCST007614"]


def fetch(url: str) -> tuple[int | None, bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "pain-sleep-audit/2026-08-23"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.status, response.read(), ""
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), str(exc)
    except Exception as exc:  # failure is retained in the audit rather than hidden
        return None, b"", repr(exc)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    targets: list[tuple[str, str, str]] = []
    for accession in ACCESSIONS:
        targets.extend(
            [
                (accession, "study", f"https://www.ebi.ac.uk/gwas/rest/api/studies/{accession}"),
                (
                    accession,
                    "associations",
                    f"https://www.ebi.ac.uk/gwas/rest/api/studies/{accession}/associations?projection=associationByStudy",
                ),
            ]
        )
    for accession, resource, url in targets:
        checked_at = dt.datetime.now(dt.timezone.utc).isoformat()
        status, payload, error = fetch(url)
        path = OUT / f"{accession}_{resource}_live.json"
        if payload:
            path.write_bytes(payload)
        valid_json = False
        record_count = ""
        try:
            parsed = json.loads(payload)
            valid_json = True
            if resource == "associations":
                record_count = len(parsed.get("_embedded", {}).get("associations", []))
        except Exception:
            pass
        rows.append(
            {
                "accession": accession,
                "resource": resource,
                "official_url": url,
                "accessed_at_utc": checked_at,
                "http_status": status if status is not None else "",
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest() if payload else "",
                "valid_json": valid_json,
                "record_count": record_count,
                "cache_file": str(path.relative_to(ROOT)) if payload else "",
                "error": error,
                "status": "Complete" if status == 200 and valid_json else "Partial",
            }
        )
    with AUDIT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"requests": len(rows), "complete": sum(r["status"] == "Complete" for r in rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

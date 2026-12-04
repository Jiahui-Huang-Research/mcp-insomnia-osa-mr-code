from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_PACKAGES = Path(r"C:\Users\USERNAME\Desktop\方案2提交材料--8.23\材料方法\environment\python_packages")
sys.path.insert(0, str(PROJECT_PACKAGES))
import fitz  # type: ignore  # noqa: E402


def timestamp() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: 04_render_pdf_pages.py PDF [PDF ...]")
    summaries: list[dict[str, object]] = []
    for argument in sys.argv[1:]:
        pdf_path = Path(argument).resolve()
        out_dir = pdf_path.parent
        doc = fitz.open(pdf_path)
        page_rows: list[dict[str, object]] = []
        for index, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            out_path = out_dir / f"page-{index}.png"
            pix.save(out_path)
            page_rows.append(
                {
                    "page": index,
                    "png": str(out_path),
                    "pixel_width": pix.width,
                    "pixel_height": pix.height,
                    "bytes": out_path.stat().st_size,
                }
            )
        doc.close()
        summary = {
            "pdf": str(pdf_path),
            "page_count": len(page_rows),
            "render_scale": 2,
            "pages": page_rows,
            "rendered_at": timestamp(),
            "pymupdf_version": fitz.__doc__.splitlines()[0] if fitz.__doc__ else "unknown",
        }
        (out_dir / "render_manifest.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        summaries.append(summary)
        print(f"PDF_RENDER_DONE\t{pdf_path}\t{len(page_rows)}", flush=True)
    print(json.dumps({"documents": len(summaries), "pages": sum(int(x["page_count"]) for x in summaries)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

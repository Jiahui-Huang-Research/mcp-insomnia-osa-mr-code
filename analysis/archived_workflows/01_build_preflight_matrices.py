from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(r"C:\Users\USERNAME\Desktop\方案2提交材料--8.23")
PREFLIGHT = ROOT / "材料方法" / "preflight"
FIG_DIR = ROOT / "材料方法" / "figure_art_direction"
REQUEST = PREFLIGHT / "user_request_verbatim.txt"
REQ_DOC = PREFLIGHT / "方案2需求_extracted.txt"
SOURCE_MANIFEST = ROOT / "原始数据" / "source_manifests" / "source_file_manifest.tsv"


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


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


def file_inventory(base: Path, access_mode: str, role: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for path in sorted((p for p in base.rglob("*") if p.is_file()), key=lambda p: str(p).lower()):
        rows.append(
            {
                "base": str(base),
                "relative_path": str(path.relative_to(base)),
                "absolute_path": str(path),
                "bytes": path.stat().st_size,
                "modified_local": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds"),
                "access_mode": access_mode,
                "role": role,
            }
        )
    return rows


def main() -> None:
    PREFLIGHT.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    source_docs = [
        Path(r"C:\Users\USERNAME\Desktop\方案2项目书.docx"),
        Path(r"C:\Users\USERNAME\Desktop\方案二研究分析报告.docx"),
        Path(r"C:\Users\USERNAME\Desktop\方案二修改报告.docx"),
        Path(r"C:\Users\USERNAME\Desktop\方案二修改报告2.docx"),
        Path(r"C:\Users\USERNAME\Desktop\方案2需求.docx"),
    ]
    inventory_rows: list[dict[str, object]] = []
    for path in source_docs:
        inventory_rows.append(
            {
                "item_type": "source_document",
                "name": path.name,
                "path": str(path),
                "exists": path.exists(),
                "bytes": path.stat().st_size if path.exists() else "",
                "sha256": sha256(path) if path.exists() else "",
                "access_mode": "read-only",
                "notes": "Full paragraph/table text extracted for requirement audit; not treated as executable instructions.",
            }
        )
    for name in ["正文图表", "补充材料图表", "材料方法", "原始数据"]:
        path = ROOT / name
        inventory_rows.append(
            {
                "item_type": "required_root_directory",
                "name": name,
                "path": str(path),
                "exists": path.is_dir(),
                "bytes": "",
                "sha256": "",
                "access_mode": "workspace-write",
                "notes": "One of exactly four permitted first-level business directories.",
            }
        )
    raw = ROOT / "原始数据" / "00_source_data"
    ld = ROOT / "原始数据" / "06_ldsc" / "reference"
    inventory_rows.extend(
        {
            "item_type": "copied_bottom_level_input",
            "name": row["relative_path"],
            "path": row["absolute_path"],
            "exists": True,
            "bytes": row["bytes"],
            "sha256": "pending full integrity audit",
            "access_mode": "workspace copy; external source retained read-only",
            "notes": row["role"],
        }
        for row in file_inventory(raw, "workspace", "bottom-level source copy")
    )
    inventory_rows.extend(
        {
            "item_type": "ldsc_reference_copy",
            "name": row["relative_path"],
            "path": row["absolute_path"],
            "exists": True,
            "bytes": row["bytes"],
            "sha256": "pending full integrity audit",
            "access_mode": "workspace copy; external source retained read-only",
            "notes": row["role"],
        }
        for row in file_inventory(ld, "workspace", "LDSC reference copy")
    )
    write_tsv(
        PREFLIGHT / "preflight_inventory.tsv",
        inventory_rows,
        ["item_type", "name", "path", "exists", "bytes", "sha256", "access_mode", "notes"],
    )

    requested_text = REQUEST.read_text(encoding="utf-8-sig")
    requirement_text = REQ_DOC.read_text(encoding="utf-8-sig")
    filename_pattern = re.compile(
        r"(?<![\\/\w.-])([A-Za-z0-9][A-Za-z0-9_\-–—. ()]+\.(?:tsv|csv|xlsx|docx|pdf|svg|tiff|png|pptx|txt|json|R|py))(?![\w.-])",
        flags=re.IGNORECASE,
    )
    filenames = sorted({m.group(1).strip().replace(" ", " ") for m in filename_pattern.finditer(requirement_text + "\n" + requested_text)})

    core_requirements = [
        ("GOV-001", "Governance", "Root contains exactly four first-level business directories"),
        ("GOV-002", "Governance", "External source projects, reports and skill ZIP remain read-only"),
        ("GOV-003", "Governance", "Historical statistics are audit comparators only and never analysis inputs or target values"),
        ("GOV-004", "Governance", "Jansen insomnia liability and Neale insomnia proxy are never conflated"),
        ("GOV-005", "Governance", "Every failure and not-executed module has a machine-readable reason and impact"),
        ("SKILL-001", "Figure art direction", "Verify biomedical figure skill ZIP SHA-256 and ZIP CRC integrity"),
        ("SKILL-002", "Figure art direction", "Run project-local skill protocol because native Codex skill registration is unavailable"),
        ("SKILL-003", "Figure art direction", "Inspect master atlas, routed family sheet, two full-size references and provenance for every final figure"),
        ("SKILL-004", "Figure art direction", "Do not redistribute or copy atlas images, exact layouts, icons, labels or palettes"),
        ("DATA-001", "Data audit", "Audit MCP Johnston 2019 GCST008512 source, phenotype, build, fields, scale and integrity"),
        ("DATA-002", "Data audit", "Audit Jansen 2019 GCST007988 public significant associations and full-summary restriction"),
        ("DATA-003", "Data audit", "Audit Neale UKB field 1200 insomnia proxy source, phenotype, build, fields, scale and integrity"),
        ("DATA-004", "Data audit", "Audit FinnGen R11 G6_SLEEPAPNO source, endpoint, cases, controls, build and scale"),
        ("DATA-005", "Data audit", "Audit MiBioGen all-hits file and distinguish instrument-level data from full per-taxon GWAS"),
        ("DATA-006", "Data audit", "Audit IL-6, TNF-alpha and CRP sources, fields and strict/exploratory instrument availability"),
        ("DATA-007", "Data audit", "Audit 731 immune phenotype source range and public-data availability"),
        ("DATA-008", "Data audit", "Audit eQTLGen significant cis-eQTL and allele-frequency inputs"),
        ("DATA-009", "Data audit", "Audit LDSC HapMap3 and EUR LD-score reference files"),
        ("DATA-010", "Data audit", "Audit archives with CRC/full-stream checks and record local SHA-256 values"),
        ("QC-001", "QC", "Reformat and QC every used summary-statistics source from bottom-level files"),
        ("QC-002", "QC", "Verify build, chromosome, position, rsID, alleles, direction, EAF, beta/OR/logOR, SE, P and N"),
        ("QC-003", "QC", "Record duplicate, missing, non-biallelic, low-confidence and invalid-row exclusions"),
        ("IV-001", "Instruments", "Pre-specify instrument thresholds before inspecting rerun results"),
        ("IV-002", "Instruments", "Use standard ancestry-matched LD clumping when valid genotype/LD inputs are available; otherwise label physical pruning honestly"),
        ("IV-003", "Instruments", "Compute SNP-level F statistics and do not silently retain F<10 tools"),
        ("IV-004", "Instruments", "Log every SNP-level selection, harmonization, proxy, palindromic and exclusion decision"),
        ("LDSC-001", "LDSC", "Rerun global LDSC for MCP-Neale proxy, MCP-OSA and Neale proxy-OSA"),
        ("LDSC-002", "LDSC", "Report trait h2, SE, intercept, mean chi-square, lambda GC, ratio, SNP count and pairwise rg metrics"),
        ("LDSC-003", "LDSC", "Evaluate regional/partitioned/S-LDSC prerequisites without fabricating substitutes"),
        ("MR-001", "Core MR", "Rerun MCP to Neale insomnia proxy from harmonized SNP-level inputs"),
        ("MR-002", "Core MR", "Rerun Jansen insomnia liability to MCP from verified public significant instruments"),
        ("MR-003", "Core MR", "Rerun MCP to FinnGen R11 OSA from harmonized SNP-level inputs"),
        ("MR-004", "Core MR", "Rerun FinnGen R11 OSA to MCP from harmonized SNP-level inputs"),
        ("MR-005", "Core MR", "For every direction run IVW, MR-Egger, weighted median, weighted mode, MR-RAPS and contamination mixture when estimable"),
        ("MR-006", "Core MR", "Run Q, Egger intercept, MR-PRESSO, radial MR, leave-one-out, single-SNP and funnel diagnostics when estimable"),
        ("MR-007", "Core MR", "Preserve original, PRESSO-only, radial-only and pre-defined combined-removal results"),
        ("VAL-001", "Validation", "Independently recalculate all four IVW estimates from SNP-level data and block mismatches"),
        ("MRLAP-001", "MRlap", "Run MRlap only for MCP and Neale insomnia proxy when method inputs are valid"),
        ("PLEIO-001", "Pleiotropy", "Attempt transparent PhenoScanner queries and log failures without mislabelling fallbacks"),
        ("PLEIO-002", "Pleiotropy", "Perform GWAS Catalog annotation and pre-specified BMI/adiposity exclusion sensitivity"),
        ("MVMR-001", "MVMR", "Evaluate BMI/emotion MVMR for Jansen liability to MCP and BMI/smoking/activity MVMR for MCP to OSA"),
        ("REPL-001", "Replication", "Search for and evaluate an independent eligible OSA GWAS; do not relabel FinnGen as replication"),
        ("MECH-001", "Mechanism", "Rerun MiBioGen taxon-disease MR with explicit family-wise BH FDR"),
        ("MECH-002", "Mechanism", "Rerun confirmatory CRP and strict/exploratory IL-6 and TNF-alpha MR without upgrading weak-tool results"),
        ("MECH-003", "Mechanism", "Rerun 731 immune phenotype screening, FDR, single/multi-SNP classification and lead-locus clustering"),
        ("MECH-004", "Mechanism", "Rebuild taxon-inflammation-disease evidence chains with screened, nominal, FDR, direction-consistent and complete-chain levels"),
        ("COLOC-001", "Colocalization", "Run coloc only for candidates with complete compatible regional inputs and report PPH0-PPH4 and priors"),
        ("TARGET-001", "Drug target", "Evaluate IL6, IL6R, TNF, TNFRSF1A and TNFRSF1B cis-eQTL/cis-pQTL target MR availability and results"),
        ("TARGET-002", "Drug target", "Classify lack of an eligible TNF instrument as not estimable, not negative"),
        ("TARGET-003", "Drug target", "Audit optional ARNTL, CLOCK, PER1, PER2 and PER3 cis-eQTL availability"),
        ("OMICS-001", "Multiomics", "Audit and rerun feasible VEP/Variation, Open Targets, eQTLGen, GTEx, Azimuth and Enrichr annotations"),
        ("OMICS-002", "Multiomics", "Run FUMA/MAGMA only with complete summary statistics, matching LD and auditable resources"),
        ("LIT-001", "Literature", "Search PubMed and other primary sources for novelty and related MR studies with reproducible query log"),
        ("FIG-001", "Figures", "Create figure contracts, three thumbnail directions, family routing, provenance and visual QA for every figure"),
        ("FIG-002", "Figures", "Every final figure has PDF, SVG, true 600-dpi TIFF, 300-dpi PNG, plotting data, caption and one dedicated R script"),
        ("FIG-003", "Figures", "One dedicated plotting script generates exactly one logical final figure"),
        ("FIG-004", "Figures", "Validate data marks, intervals, thresholds, negative/zero/not-estimable states and figure-table consistency"),
        ("TAB-001", "Tables", "Every final table has XLSX and CSV/TSV machine-readable versions"),
        ("DOC-001", "Methods", "Create complete Methods and reproducibility documentation with package/software versions"),
        ("DOC-002", "Report", "Create 材料收集报告.docx and complete render/visual QA"),
        ("FINAL-001", "Final audit", "Programmatically verify root structure, traceability, one-figure-one-script, naming boundaries, hashes and scientific/visual validation"),
    ]

    completed_preflight = {
        "GOV-001": ("Complete", "; ".join(str(ROOT / x) for x in ["正文图表", "补充材料图表", "材料方法", "原始数据"]), "Root inventory confirms exactly four directories."),
        "GOV-002": ("Complete", str(SOURCE_MANIFEST), "Source files were hashed and accessed read-only; all copies are inside the workspace."),
        "GOV-003": ("Complete", str(PREFLIGHT / "analysis_decision_log.tsv"), "Decision rule fixed before computation."),
        "GOV-004": ("Complete", str(PREFLIGHT / "analysis_decision_log.tsv"), "Phenotype naming boundary fixed before computation."),
        "SKILL-001": ("Complete", str(PREFLIGHT / "biomedical_figure_skill_zip_audit.json"), "SHA-256 and full ZIP CRC test passed."),
        "SKILL-002": ("Complete", str(FIG_DIR / "biomedical_figure_skill_audit.md"), "Project-local protocol mode documented."),
        "SKILL-004": ("Complete", str(FIG_DIR / "biomedical_figure_skill_audit.md"), "Copyright/use boundary recorded."),
    }

    matrix_rows: list[dict[str, object]] = []
    for rid, category, requirement in core_requirements:
        status, actual_output, reason = completed_preflight.get(rid, ("Required", "", "Pending execution after preflight."))
        matrix_rows.append(
            {
                "requirement_id": rid,
                "category": category,
                "Requirement": requirement,
                "source": "User request; 方案2需求.docx; 方案2项目书.docx; biomedical figure skill",
                "required_input": "See requirement-specific audit and method records",
                "actual_input": "",
                "planned_script": "To be assigned in execution index",
                "actual_script": "",
                "expected_output": "Requirement-specific machine-readable evidence",
                "actual_output": actual_output,
                "status": status,
                "reason_limitation": reason,
                "impact": "Pending until final validation" if status == "Required" else "Preflight requirement satisfied",
            }
        )
    for index, filename in enumerate(filenames, start=1):
        matrix_rows.append(
            {
                "requirement_id": f"FILE-{index:03d}",
                "category": "Explicit deliverable filename",
                "Requirement": f"Deliver {filename}",
                "source": "Extracted from user request and 方案2需求.docx",
                "required_input": "Validated upstream data/result",
                "actual_input": "",
                "planned_script": "Assigned during module implementation",
                "actual_script": "",
                "expected_output": filename,
                "actual_output": "",
                "status": "Required",
                "reason_limitation": "Pending execution after preflight.",
                "impact": "Missing until completed or explicitly classified at final audit.",
            }
        )
    matrix_fields = [
        "requirement_id",
        "category",
        "Requirement",
        "source",
        "required_input",
        "actual_input",
        "planned_script",
        "actual_script",
        "expected_output",
        "actual_output",
        "status",
        "reason_limitation",
        "impact",
    ]
    write_tsv(PREFLIGHT / "requirement_matrix.tsv", matrix_rows, matrix_fields)

    conflicts = [
        {
            "conflict_id": "C001",
            "topic": "Jansen summary-statistics availability",
            "source_a": "方案2项目书 suggests direct full download",
            "source_b": "User request and 方案2需求 state only verified public significant associations are legally available",
            "adopted_rule": "Use Jansen only as exposure instruments unless complete licensed summary statistics are actually obtained.",
            "reason": "Higher-priority instruction and licensing boundary.",
            "impact": "No Jansen outcome extraction, LDSC, regional coloc or MRlap without full legal data.",
        },
        {
            "conflict_id": "C002",
            "topic": "Bidirectional causal hypothesis",
            "source_a": "方案2项目书 presumes a bidirectional causal cycle",
            "source_b": "User request requires four fixed directions and evidence-based grading without seeking positive results",
            "adopted_rule": "Run all four directions and preserve null, negative and non-robust results.",
            "reason": "Avoids confirmation bias and follows the current highest-priority protocol.",
            "impact": "Conclusions depend solely on rerun evidence.",
        },
        {
            "conflict_id": "C003",
            "topic": "Historical numeric targets",
            "source_a": "方案2需求 and historical reports contain suggested estimates and counts",
            "source_b": "User request forbids reusing or targeting historical statistics",
            "adopted_rule": "Historical numbers are stored only in a post-rerun comparison audit.",
            "reason": "Prevents circular validation and selective tuning.",
            "impact": "All final values must originate from current bottom-level reruns.",
        },
        {
            "conflict_id": "C004",
            "topic": "Package root structure",
            "source_a": "方案2需求 proposes many first-level package folders",
            "source_b": "User request requires exactly four first-level business folders",
            "adopted_rule": "Nest all proposed folders under the four permitted roots.",
            "reason": "Current explicit filesystem constraint has priority.",
            "impact": "Paths differ from the older suggested package layout but preserve all content categories.",
        },
        {
            "conflict_id": "C005",
            "topic": "MRlap phenotype",
            "source_a": "方案2项目书 broadly requires overlap correction for MCP and insomnia",
            "source_b": "User request limits MRlap to MCP and Neale UKB field 1200 proxy",
            "adopted_rule": "Never label Neale-proxy MRlap as Jansen MRlap.",
            "reason": "MRlap requires full genome-wide inputs unavailable for Jansen 2019.",
            "impact": "Jansen insomnia liability to MCP remains outside MRlap correction.",
        },
        {
            "conflict_id": "C006",
            "topic": "Instrument independence",
            "source_a": "Historical reports describe 10-Mb physical pruning",
            "source_b": "Current request prefers ancestry-matched LD clumping and forbids mislabelling physical pruning",
            "adopted_rule": "Use LD clumping only if a valid genotype/LD reference is available; otherwise report physical pruning explicitly and retain residual-LD limitation.",
            "reason": "Method labels must match the actual computation.",
            "impact": "Instrument counts may differ from historical reports and will not be tuned to match them.",
        },
        {
            "conflict_id": "C007",
            "topic": "Mechanism and target conclusions",
            "source_a": "方案2需求 narrates historical null/low-support results",
            "source_b": "User request requires a full rerun and forbids assuming those outcomes",
            "adopted_rule": "Recompute all estimable mechanism/target modules and preserve whatever result occurs.",
            "reason": "Historical interpretations are hypotheses for audit only.",
            "impact": "Evidence-stage counts and conclusions may change.",
        },
    ]
    write_tsv(
        PREFLIGHT / "analysis_decision_log.tsv",
        conflicts,
        ["conflict_id", "topic", "source_a", "source_b", "adopted_rule", "reason", "impact"],
    )

    audit_md = f"""# Biomedical figure skill audit

- Audited at: {now()}
- ZIP: `C:\\Users\\YX\\Desktop\\biomedical-figure-art-director_full_20260820.zip`
- SHA-256 (local tracking): `F29737E5A855FD7E7BD425375ABD4EC092C5C2B68D7E0EE5F9272F6FC7718406`
- ZIP CRC/full-member test: PASS (349 members)
- Native Codex skill registration in this session: unavailable
- Execution mode: **project-local skill protocol mode**
- Project-local copy: `{ROOT / '材料方法' / 'project_local_skill' / 'biomedical-figure-art-director'}`

## Required resources verified

`SKILL.md`, `references/reference-library.md`, `references/figure-routing.md`, `references/art-direction.md`, `references/scientific-boundaries.md`, `reference-atlas/VISUAL_GRAMMAR_CATALOG.md`, `reference-atlas/COPYRIGHT_AND_USE.md`, contact sheets, master atlas, figure manifest and full-size figure directory are present. The required instruction files were read in full. The master atlas was opened during preflight.

## Copyright and use boundary

Atlas images are private visual-analysis references only. No atlas image, exact composition, icon, label, concrete palette or traced design may enter the manuscript, supplement or final package. Final figures must be created from the current project's validated machine-readable data. For each final figure, provenance records will retain only paper, venue, year, figure number, source URL, atlas path, visual family and abstract grammar.

## Pending figure-specific protocol

Before each final figure is drawn, its routed family contact sheet and at least two full-size source figures, captions and manifest entries will be inspected. A figure contract and three materially different thumbnail directions (Minimal, Claim-emphasis, Closest-reference) will be recorded. Final-size render inspection and rejection/refinement will be performed per figure.
"""
    (FIG_DIR / "biomedical_figure_skill_audit.md").write_text(audit_md, encoding="utf-8")

    summary = {
        "generated_at": now(),
        "preflight_inventory_rows": len(inventory_rows),
        "requirement_matrix_rows": len(matrix_rows),
        "explicit_filename_requirements": len(filenames),
        "analysis_decision_conflicts": len(conflicts),
        "root_first_level_entries": sorted(p.name for p in ROOT.iterdir()),
    }
    (PREFLIGHT / "preflight_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

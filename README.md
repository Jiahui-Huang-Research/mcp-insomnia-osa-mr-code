# Multisite chronic pain, insomnia and obstructive sleep apnea: analysis code

This repository contains code and derived figure data for the manuscript on four prespecified Mendelian randomization directions. It was assembled on 3 December 2026 from the local 23 November 2026 submission package.

## Contents

- `analysis/mr_clumping/`: LD clumping, harmonization and primary MR scripts; candidate and clumped variant lists; rerun PLINK logs in `rerun_logs/`.
- `analysis/colocalization/`: regional colocalization scripts and summary outputs, including the separate FinnGen insomnia phenotype validation.
- `analysis/archived_workflows/`: earlier analysis and audit scripts retained for provenance. These are historical workflows and are not presented as the current source of every reported estimate.
- `results/sensitivity/`: summary data for selected sensitivity analyses.
- `figures/`: scripts and small source tables for main and supplementary figures.

## Data and reproducibility boundary

Full GWAS summary statistics, the 1000 Genomes reference panel, and four large per-variant regional tables are **not included**. Obtain the input datasets from their original providers under their applicable access terms. The historical scripts use the original analysis environment and may require path and dependency configuration before rerunning. Supplementary figure engines accept `MCP_OSA_PACKAGE_ROOT`, `MCP_OSA_OLD_SUPP`, and `MCP_OSA_FIGURE_OUTPUT` as environment variables.

The PLINK logs in `analysis/mr_clumping/rerun_logs/` document a run on 14 November 2026. They are not logs from the initial 10 November run. The derived lists and outputs should be interpreted together with the manuscript's methods and data availability statement.

This repository does not assert that every analysis can be reproduced from the files here alone. No software license has yet been selected.

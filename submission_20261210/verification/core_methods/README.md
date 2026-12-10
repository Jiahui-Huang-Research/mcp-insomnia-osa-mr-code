# Reproducing the verified methods

Use R 4.6.1, TwoSampleMR 0.7.9, MendelianRandomization 0.10.0 and rootSolve 1.8.2.4. The unmodified mr.raps 0.4.3 source files required for the verified estimator are included under raps_source. No complete mr.raps installation is assumed. Source: https://github.com/qingyuanzhao/mr.raps (GPL-3).

From this directory run:

    Rscript audit_methods.R .
    Rscript audit_raps.R .
    python consolidate.py
    Rscript draw_verified_main.R .

Python consolidation uses the standard library only. Native R objects, exact values, bootstrap parameters and versions are under verified. The archived_sources scripts document the earlier implementation for the diagnostic comparison; do not use those scripts to generate the corrected primary tables. IVW values come from ivw_reference.csv, already independently verified from current_harmonised.csv. No SNP is selected, removed or re-clumped by these scripts.

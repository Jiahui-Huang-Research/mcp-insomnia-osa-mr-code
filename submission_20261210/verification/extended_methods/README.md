# Reproducing the extended-method checks

Use R 4.6.1 and MendelianRandomization 0.10.0. Unmodified RadialMR 1.2.4 functions and the author's corrected 1.2.5 ivw_radial source are included. The 1.2.5 function uses the included format_radial helper on these formatted inputs. Third-party source retains its original authorship and licensing; see the original repositories and supplied DESCRIPTION.

Run from this directory:

    Rscript audit_extended.R .
    Rscript verify_radial_corrected.R .
    Rscript draw_s7.R .

The audit checks stored native PRESSO objects, independently reconstructs raw/corrected regressions, global observed RSS and per-variant observed residuals, and refits standard IVW after all exclusions. It does not rerun Monte Carlo simulations. For an optional fresh simulation replay run `Rscript rerun_presso_simulations.R .`; those outputs go to a separate directory and must be compared with the archived objects before use. The optional simulation script was not executed during this audit.

Archived source scripts document the delivered workflow and may contain original environment paths; they are provenance records, not the portable entry points. Verified results, exact P-bound strings, native objects and checks are under verified. conmix_verified.csv retains the historically derived nominal SE as a diagnostic column; it is not a native method SE and is not used in the revised tables.

Radial sources: https://github.com/WSpiller/RadialMR
PRESSO source: https://github.com/rondolab/MR-PRESSO
Radial changelog: https://wspiller.github.io/RadialMR/news/index.html

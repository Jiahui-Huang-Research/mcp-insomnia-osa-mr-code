# Rebuilding the supporting figures

Run `Rscript render.R` with R and jsonlite installed and Arial available to the Cairo PDF device. The script resolves paths relative to itself. It reads the staged CSVs in `inputs/` and the stratified exclusion results in `S8/`. It writes S1–S6 and S8–S17 to the adjacent `01_Supporting_Figures/` folder and panel geometry to `05_Quality_Control/`. It requires no network access.

For S7, run `Rscript S7/draw_s7.R S7` from this directory. The resulting PDF, PNG and TIFF are written to `S7/figures/`. The distributed S7 PDF is the verified original.

The code reuses archived statistical outputs. Embedded checks independently reproduce leave-one-out coefficients and standard errors, BH-adjusted values in the specified screening families, the S16 intercept tests against the verified method table, and the S17 regional posterior maxima. Scope decisions for S8, S9 and S17 are documented in the quality-control report.

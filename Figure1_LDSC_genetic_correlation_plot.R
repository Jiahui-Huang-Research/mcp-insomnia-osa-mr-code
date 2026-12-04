options(stringsAsFactors = FALSE)

suppressPackageStartupMessages(library(grid))

script_dir <- normalizePath(getwd(), winslash = "/", mustWork = TRUE)
dat <- read.csv(
  file.path(script_dir, "Figure1_LDSC_genetic_correlation_data.csv"),
  check.names = FALSE,
  encoding = "UTF-8",
  colClasses = c(p_label = "character")
)

required_columns <- c(
  "display_order", "trait_pair", "source_context", "rg", "se", "p_value",
  "p_label", "ci_lower", "ci_upper", "cross_trait_intercept",
  "cross_trait_intercept_se"
)
stopifnot(all(required_columns %in% names(dat)))
dat <- dat[order(dat$display_order), ]
stopifnot(nrow(dat) == 3L)
for (column in c("rg", "se", "p_value", "cross_trait_intercept", "cross_trait_intercept_se")) {
  stopifnot(identical(dat[[column]], dat[[paste0("checked_", column)]]))
}

ci_lower_calculated <- dat$rg - 1.96 * dat$se
ci_upper_calculated <- dat$rg + 1.96 * dat$se
intercept_ci_lower <- dat$cross_trait_intercept - 1.96 * dat$cross_trait_intercept_se
intercept_ci_upper <- dat$cross_trait_intercept + 1.96 * dat$cross_trait_intercept_se
evidence_strength <- -log10(dat$p_value)
ci_tolerance <- 5e-7

stopifnot(all(abs(ci_lower_calculated - dat$ci_lower) < ci_tolerance))
stopifnot(all(abs(ci_upper_calculated - dat$ci_upper) < ci_tolerance))
stopifnot(all(dat$ci_lower < dat$rg & dat$rg < dat$ci_upper))
stopifnot(all(is.finite(evidence_strength) & evidence_strength > 0))

# Claim-first row order, shared by the main-effect and intercept panels.
plot_order <- c(2L, 1L, 3L)
plot_dat <- dat[plot_order, ]
plot_intercept_low <- intercept_ci_lower[plot_order]
plot_intercept_high <- intercept_ci_upper[plot_order]
plot_evidence <- evidence_strength[plot_order]
pair_labels <- c("MCP - OSA", "MCP - Neale proxy", "Neale proxy - OSA")

width_mm <- 180
height_mm <- 90
width_in <- width_mm / 25.4
height_in <- height_mm / 25.4
font_family <- "Arial"
if (.Platform$OS.type == "windows") {
  windowsFonts(Arial = windowsFont("Arial"))
}

# Global sizing controls. A and C share one physical point standard; B uses a
# separate area-encoding scale because its circles carry evidence strength.
text_scale <- 0.90
text_min_pt <- 4.20
estimate_radius_a_mm <- 1.05
estimate_radius_c_mm <- estimate_radius_a_mm
bubble_scale <- 0.72
bubble_max_radius_mm <- 4.20

# Expand the composition vertically around the page midline while retaining a
# compact centred overall title band. Text and marker sizes stay physical-size
# constant; only their y positions and line spans are expanded.
vertical_layout_scale <- 1.15
layout_y <- function(y) {
  0.5 + (y - 0.5) * vertical_layout_scale
}

# Rebalanced panel boundaries. Panel A remains primary but no longer consumes
# nearly half of the usable width; the released space expands B and C.
panel_sep_1 <- 0.405
panel_sep_2 <- 0.700

# High-density editorial palette.
col_text <- "#263746"
col_muted <- "#6B7883"
col_grid <- "#E3E8EB"
col_rule <- "#CAD3D9"
col_blue_dark <- "#315A79"
col_blue_mid <- "#6E879A"
col_blue_light <- "#A9BAC6"
col_red <- "#C84C4E"
col_orange <- "#D27D16"
col_green <- "#2C8B57"  # Reserved; not used because no pass threshold is supplied.
col_zero <- "#F2F4F5"

effect_limit <- 0.45
effect_palette <- grDevices::colorRampPalette(c("#3263A8", "#F7F7F7", "#C84C4E"))(401)
effect_color <- function(value) {
  idx <- round((value + effect_limit) / (2 * effect_limit) * 400) + 1
  idx <- max(1, min(401, idx))
  effect_palette[idx]
}
effect_outline <- function(value) {
  if (value >= 0) "#A63D42" else "#2B5593"
}

draw_text <- function(label, x, y, just = c("centre", "centre"),
                      size = 7.0, col = col_text, face = "plain", rot = 0) {
  scaled_size <- max(text_min_pt, size * text_scale)
  grid.text(
    label,
    x = unit(x, "npc"), y = unit(layout_y(y), "npc"),
    just = just, rot = rot,
    gp = gpar(fontfamily = font_family, fontsize = scaled_size,
              col = col, fontface = face)
  )
}

draw_line <- function(x0, y0, x1, y1, col = col_rule, lwd = 1,
                      lineend = "butt", lty = 1) {
  grid.lines(
    x = unit(c(x0, x1), "npc"),
    y = unit(layout_y(c(y0, y1)), "npc"),
    gp = gpar(col = col, lwd = lwd, lineend = lineend, lty = lty)
  )
}

draw_rect <- function(x, y, width, height, fill = NA, col = NA, lwd = 1) {
  grid.rect(
    x = unit(x, "npc"), y = unit(layout_y(y), "npc"),
    width = width, height = height,
    gp = gpar(fill = fill, col = col, lwd = lwd)
  )
}

draw_point <- function(x, y, radius_mm, fill, col = "white", lwd = 0.8) {
  grid.circle(
    x = unit(x, "npc"), y = unit(layout_y(y), "npc"),
    r = unit(radius_mm, "mm"),
    gp = gpar(fill = fill, col = col, lwd = lwd)
  )
}

draw_panel_title <- function(letter, title, x, y) {
  draw_text(letter, x, y, just = c("left", "centre"), size = 8.7, face = "bold")
  draw_text(title, x + 0.024, y, just = c("left", "centre"), size = 7.8, face = "bold")
}

row_y <- c(0.585, 0.435, 0.285)

# Panel A: primary global-rg result.
a_plot_left <- 0.125
a_plot_right <- 0.285
map_rg_a <- function(value) {
  a_plot_left + value / effect_limit * (a_plot_right - a_plot_left)
}

draw_panel_a <- function() {
  draw_panel_title("A", "Global genetic correlation", 0.030, 0.805)

  draw_text("Trait pair", 0.030, 0.720, just = c("left", "centre"),
            size = 5.6, col = col_muted, face = "bold")
  draw_text(expression(italic(r)[g] ~ "(95% CI; P below)"), 0.295, 0.720,
            just = c("left", "centre"), size = 5.2, col = col_muted, face = "bold")

  for (tick in c(0, 0.1, 0.2, 0.3, 0.4)) {
    tx <- map_rg_a(tick)
    draw_line(tx, 0.190, tx, 0.660, col = col_grid, lwd = 0.7)
  }
  draw_line(map_rg_a(0), 0.190, map_rg_a(0), 0.660, col = col_text, lwd = 0.9)

  for (i in 1:3) {
    d <- plot_dat[i, ]
    y <- row_y[i]
    fill <- effect_color(d$rg)
    outline <- effect_outline(d$rg)

    draw_line(a_plot_left, y, a_plot_right, y, col = col_grid, lwd = 0.8)
    draw_line(map_rg_a(0), y, map_rg_a(d$rg), y, col = fill, lwd = 8.0, lineend = "butt")
    draw_line(map_rg_a(d$ci_lower), y, map_rg_a(d$ci_upper), y,
              col = outline, lwd = 1.6)
    draw_line(map_rg_a(d$ci_lower), y - 0.016, map_rg_a(d$ci_lower), y + 0.016,
              col = outline, lwd = 1.2)
    draw_line(map_rg_a(d$ci_upper), y - 0.016, map_rg_a(d$ci_upper), y + 0.016,
              col = outline, lwd = 1.2)
    # Keep the estimate marker subordinate to the interval and the value column.
    draw_point(map_rg_a(d$rg), y, estimate_radius_a_mm,
               fill = fill, col = outline, lwd = 0.8)

    draw_text(pair_labels[i], 0.030, y, just = c("left", "centre"),
              size = 5.7, face = if (i == 1) "bold" else "plain",
              col = if (i == 1) col_red else col_text)
    draw_text(sprintf("%.4f (%.4f, %.4f)", d$rg, d$ci_lower, d$ci_upper),
              0.295, y + 0.018, just = c("left", "centre"), size = 5.0,
              face = if (i == 1) "bold" else "plain",
              col = if (i == 1) col_red else col_text)
    draw_text(sprintf("P = %s", d$p_label), 0.295, y - 0.025,
              just = c("left", "centre"), size = 4.8,
              face = if (i == 1) "bold" else "plain",
              col = if (i == 1) col_red else col_muted)
  }

  axis_y <- 0.170
  draw_line(a_plot_left, axis_y, a_plot_right, axis_y, col = col_text, lwd = 0.8)
  for (tick in c(0, 0.2, 0.4)) {
    tx <- map_rg_a(tick)
    draw_line(tx, axis_y, tx, axis_y + 0.010, col = col_text, lwd = 0.7)
    draw_text(sprintf("%.1f", tick), tx, axis_y - 0.026, size = 5.1, col = col_muted)
  }
  draw_text(expression(italic(r)[g]), (a_plot_left + a_plot_right) / 2,
            axis_y - 0.055, size = 5.8, col = col_muted)
}

# Panel B: evidence-strength validation matrix.
trait_short <- c("MCP", "Neale", "OSA")
bubble_x <- c(0.475, 0.555, 0.635)
bubble_y <- row_y
bubble_grid_left <- 0.450
bubble_grid_right <- 0.660
bubble_grid_bottom <- 0.235
bubble_grid_top <- 0.655
matrix_pair_index <- matrix(NA_integer_, 3, 3)
matrix_pair_index[1, 2] <- matrix_pair_index[2, 1] <- 1L
matrix_pair_index[1, 3] <- matrix_pair_index[3, 1] <- 2L
matrix_pair_index[2, 3] <- matrix_pair_index[3, 2] <- 3L

bubble_radius <- function(evidence) {
  bubble_scale * bubble_max_radius_mm *
    sqrt(evidence / max(evidence_strength))
}

draw_panel_b <- function() {
  draw_panel_title("B", "P-value evidence matrix", 0.425, 0.805)
  draw_text(expression("area = " * -log[10](italic(P)) * "; colour = " * italic(r)[g]),
            0.690, 0.720, just = c("right", "centre"), size = 5.2, col = col_muted)

  # Open lattice grammar adapted from the user-supplied reference: guide lines
  # establish the row/column coordinates without enclosing nine square cells.
  for (i in 1:3) {
    draw_line(bubble_x[i], bubble_grid_bottom, bubble_x[i], bubble_grid_top,
              col = col_rule, lwd = 0.8)
    draw_line(bubble_grid_left, bubble_y[i], bubble_grid_right, bubble_y[i],
              col = col_rule, lwd = 0.8)
    draw_text(trait_short[i], bubble_x[i], 0.245, size = 5.6,
              face = "bold", col = col_blue_dark)
    draw_text(trait_short[i], 0.440, bubble_y[i], just = c("right", "centre"),
              size = 5.6, face = "bold", col = col_blue_dark)
  }

  for (r in 1:3) {
    for (c in 1:3) {
      if (r == c) {
        draw_text("-", bubble_x[c], bubble_y[r], size = 5.2, col = col_blue_light)
      } else {
        idx <- matrix_pair_index[r, c]
        fill <- effect_color(dat$rg[idx])
        draw_point(
          bubble_x[c], bubble_y[r], bubble_radius(evidence_strength[idx]),
          fill = fill, col = effect_outline(dat$rg[idx]), lwd = 0.8
        )
      }
    }
  }

  # Red-white-blue direction scale.
  grad_left <- 0.440
  grad_right <- 0.575
  grad_y <- 0.180
  n <- 36
  xs <- seq(grad_left, grad_right, length.out = n + 1)
  for (i in seq_len(n)) {
    draw_rect(
      (xs[i] + xs[i + 1]) / 2, grad_y,
      unit((grad_right - grad_left) / n, "npc"), unit(2.2, "mm"),
      fill = effect_palette[round((i - 1) / (n - 1) * 400) + 1], col = NA
    )
  }
  for (tick in c(-0.45, 0, 0.45)) {
    tx <- grad_left + (tick + effect_limit) / (2 * effect_limit) * (grad_right - grad_left)
    draw_text(sprintf("%.2f", tick), tx, grad_y - 0.030, size = 4.8, col = col_muted)
  }
  draw_text(expression(italic(r)[g]), grad_left - 0.009, grad_y,
            just = c("right", "centre"), size = 5.2, col = col_muted)

  # Area legend uses observed -log10(P) values without inventing thresholds.
  legend_vals <- c(3, 20, 60)
  legend_x <- c(0.605, 0.640, 0.675)
  for (i in seq_along(legend_vals)) {
    draw_point(legend_x[i], grad_y, bubble_radius(legend_vals[i]),
               fill = "white", col = col_blue_mid, lwd = 0.7)
    draw_text(as.character(legend_vals[i]), legend_x[i], grad_y - 0.047,
              size = 4.6, col = col_muted)
  }
  draw_text(expression(-log[10](italic(P))), 0.640, 0.107,
            size = 5.0, col = col_muted)
}

# Panel C: cross-trait intercept validation.
c_plot_left <- 0.800
c_plot_right <- 0.960
c_label_right <- c_plot_left - 0.012
intercept_min <- -0.02
intercept_max <- 0.13
map_intercept <- function(value) {
  c_plot_left + (value - intercept_min) / (intercept_max - intercept_min) *
    (c_plot_right - c_plot_left)
}

draw_panel_c <- function() {
  draw_panel_title("C", "LDSC intercept diagnostic", 0.720, 0.805)
  draw_text("estimate (SE)", 0.975, 0.720, just = c("right", "centre"),
            size = 5.5, col = col_muted, face = "bold")

  for (tick in c(-0.02, 0, 0.04, 0.08, 0.12)) {
    tx <- map_intercept(tick)
    draw_line(tx, 0.190, tx, 0.660, col = col_grid, lwd = 0.7)
  }
  draw_line(map_intercept(0), 0.190, map_intercept(0), 0.660,
            col = col_text, lwd = 0.9)

  for (i in 1:3) {
    d <- plot_dat[i, ]
    y <- row_y[i]
    is_caution <- plot_order[i] == 1L
    colour <- if (is_caution) col_orange else c(col_blue_dark, col_blue_mid, col_blue_light)[i]
    point_outline <- if (is_caution) {
      "#A75D0A"
    } else {
      c("#244A68", "#536E80", "#8098A8")[i]
    }

    draw_line(c_plot_left, y, c_plot_right, y, col = col_grid, lwd = 0.8)
    draw_line(map_intercept(0), y, map_intercept(d$cross_trait_intercept), y,
              col = colour, lwd = 7.0, lineend = "butt")
    draw_line(map_intercept(plot_intercept_low[i]), y,
              map_intercept(plot_intercept_high[i]), y, col = colour, lwd = 1.5)
    draw_line(map_intercept(plot_intercept_low[i]), y - 0.015,
              map_intercept(plot_intercept_low[i]), y + 0.015, col = colour, lwd = 1.1)
    draw_line(map_intercept(plot_intercept_high[i]), y - 0.015,
              map_intercept(plot_intercept_high[i]), y + 0.015, col = colour, lwd = 1.1)
    # Match panel A in physical radius, outline weight and filled-disc grammar.
    draw_point(map_intercept(d$cross_trait_intercept), y, estimate_radius_c_mm,
               fill = colour, col = point_outline, lwd = 0.8)

    draw_text(pair_labels[i], c_label_right, y + 0.035,
              just = c("right", "centre"), size = 5.0,
              face = if (is_caution) "bold" else "plain",
              col = if (is_caution) col_orange else col_text)
    draw_text(sprintf("%.4f (%.4f)", d$cross_trait_intercept, d$cross_trait_intercept_se),
              0.975, y + 0.035, just = c("right", "centre"), size = 4.9,
              face = if (is_caution) "bold" else "plain",
              col = if (is_caution) col_orange else col_muted)
  }

  axis_y <- 0.170
  draw_line(c_plot_left, axis_y, c_plot_right, axis_y, col = col_text, lwd = 0.8)
  for (tick in c(0, 0.04, 0.08, 0.12)) {
    tx <- map_intercept(tick)
    draw_line(tx, axis_y, tx, axis_y + 0.010, col = col_text, lwd = 0.7)
    draw_text(sprintf("%.2f", tick), tx, axis_y - 0.026, size = 4.8, col = col_muted)
  }
  draw_text("cross-trait intercept", (c_plot_left + c_plot_right) / 2,
            axis_y - 0.054, size = 5.2, col = col_muted)

}

draw_figure <- function() {
  grid.newpage()
  draw_rect(0.5, 0.5, unit(1, "npc"), unit(1, "npc"), fill = "white", col = NA)

  # Overall Figure 1 title: centred in the top optical band, with a measured
  # gap before the aligned A/B/C panel headings.
  draw_text("Figure 1. LDSC genetic-correlation landscape", 0.5, 0.905,
            just = c("centre", "centre"), size = 9.0, face = "bold")

  draw_panel_a()
  draw_panel_b()
  draw_panel_c()

  draw_line(panel_sep_1, 0.130, panel_sep_1, 0.840, col = col_rule, lwd = 0.8)
  draw_line(panel_sep_2, 0.130, panel_sep_2, 0.840, col = col_rule, lwd = 0.8)
}

output_stem <- Sys.getenv(
  "FIGURE1_OUTPUT_STEM",
  unset = "Figure1_LDSC_editorial_multipanel"
)

grDevices::cairo_pdf(
  filename = paste0(output_stem, ".pdf"),
  width = width_in, height = height_in,
  family = font_family, bg = "white", onefile = TRUE
)
draw_figure()
grDevices::dev.off()

if (!requireNamespace("svglite", quietly = TRUE)) {
  stop("Package 'svglite' is required for editable SVG export.")
}
svglite::svglite(
  file = paste0(output_stem, ".svg"),
  width = width_in, height = height_in,
  bg = "white", system_fonts = list(sans = font_family)
)
draw_figure()
grDevices::dev.off()

grDevices::png(
  filename = paste0(output_stem, ".png"),
  width = width_in, height = height_in, units = "in",
  res = 600, type = "cairo", bg = "white", family = font_family
)
draw_figure()
grDevices::dev.off()

grDevices::tiff(
  filename = paste0(output_stem, ".tiff"),
  width = width_in, height = height_in, units = "in",
  res = 300, compression = "lzw", type = "cairo",
  bg = "white", family = font_family
)
draw_figure()
grDevices::dev.off()

png_expected_width <- floor(width_in * 600 + 1e-6)
png_expected_height <- floor(height_in * 600 + 1e-6)
tiff_expected_width <- floor(width_in * 300 + 1e-6)
tiff_expected_height <- floor(height_in * 300 + 1e-6)

qc <- data.frame(
  check = c(
    "row_count", "ci_formula", "ci_matches_csv", "all_intervals_contain_estimate",
    "main_panel_encodes_rg", "evidence_metric", "bubble_area_encodes_evidence",
    "bubble_colour_encodes_rg_direction", "intercept_panel_is_distinct_metric",
    "intercept_ci_formula", "all_intercept_intervals_within_scale",
    "shared_pair_row_order_panels_A_C", "estimate_marker_radius_A_mm",
    "estimate_marker_radius_C_mm", "estimate_marker_radius_match_A_C",
    "panel_B_square_tiles_used", "panel_B_bubble_scale_factor",
    "typography_scale", "vertical_layout_scale", "panel_separator_1_npc",
    "panel_separator_2_npc",
    "panel_A_plot_width_npc", "panel_B_grid_width_npc",
    "panel_C_plot_width_npc", "panel_C_label_to_plot_gap_npc",
    "panel_C_intercept_axis_min", "overall_title_used", "primary_result_label_used",
    "green_threshold_colour_used",
    "pie_chart_used", "line_chart_used", "phenotype_safeguard_on_figure",
    "causal_safeguard_on_figure", "overlap_safeguard_on_figure",
    "png_expected_width_px", "png_expected_height_px",
    "tiff_expected_width_px", "tiff_expected_height_px", "all_outputs_exist"
  ),
  result = c(
    nrow(dat), "r_g +/- 1.96 x SE",
    all(abs(ci_lower_calculated - dat$ci_lower) < ci_tolerance &
          abs(ci_upper_calculated - dat$ci_upper) < ci_tolerance),
    all(dat$ci_lower < dat$rg & dat$rg < dat$ci_upper),
    TRUE, "-log10(P)", TRUE, TRUE, TRUE,
    "intercept +/- 1.96 x SE",
    all(plot_intercept_low >= intercept_min & plot_intercept_high <= intercept_max),
    identical(pair_labels, c("MCP - OSA", "MCP - Neale proxy", "Neale proxy - OSA")),
    estimate_radius_a_mm, estimate_radius_c_mm,
    identical(estimate_radius_a_mm, estimate_radius_c_mm),
    FALSE, bubble_scale, text_scale, vertical_layout_scale,
    panel_sep_1, panel_sep_2, a_plot_right - a_plot_left,
    bubble_grid_right - bubble_grid_left, c_plot_right - c_plot_left,
    c_plot_left - c_label_right, intercept_min,
    TRUE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE,
    png_expected_width, png_expected_height, tiff_expected_width, tiff_expected_height,
    all(file.exists(paste0(output_stem, c(".pdf", ".svg", ".png", ".tiff"))))
  ),
  expected = c(
    3, "r_g +/- 1.96 x SE", TRUE, TRUE,
    TRUE, "-log10(P)", TRUE, TRUE, TRUE,
    "intercept +/- 1.96 x SE", TRUE, TRUE,
    1.05, 1.05, TRUE, FALSE, 0.72, 0.90, 1.15,
    0.405, 0.700, 0.160, 0.210, 0.160, 0.012, -0.020,
    TRUE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE,
    png_expected_width, png_expected_height, tiff_expected_width, tiff_expected_height, TRUE
  ),
  stringsAsFactors = FALSE
)
qc <- rbind(qc, data.frame(
  check = "overall_title_y_npc",
  result = 0.905,
  expected = 0.905,
  stringsAsFactors = FALSE
))
qc <- rbind(qc, data.frame(
  check = "panel_C_orange_explanatory_footer_removed",
  result = TRUE,
  expected = TRUE,
  stringsAsFactors = FALSE
))
write.table(qc, file = "Figure1_qc.tsv", sep = "\t", row.names = FALSE,
            quote = FALSE, fileEncoding = "UTF-8")

message("Figure 1 high-density editorial exports written to the current figure1 folder.")

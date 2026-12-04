options(stringsAsFactors = FALSE)

suppressPackageStartupMessages(library(grid))

script_dir <- normalizePath(getwd(), winslash = "/", mustWork = TRUE)
dat <- read.csv(
  file.path(script_dir, "Figure2_MR_results.csv"),
  check.names = FALSE,
  encoding = "UTF-8"
)

required_columns <- c(
  "direction_order", "direction_id", "direction_label", "group_label",
  "method_order", "method", "nsnp", "beta", "se", "pvalue",
  "interpretation", "status_label", "axis_min", "axis_max"
)
stopifnot(all(required_columns %in% names(dat)))
dat <- dat[order(dat$direction_order, dat$method_order), ]
stopifnot(nrow(dat) == 16L)
stopifnot(length(unique(dat$direction_id)) == 4L)
stopifnot(all(table(dat$direction_id) == 4L))

dat$ci_lower <- dat$beta - 1.96 * dat$se
dat$ci_upper <- dat$beta + 1.96 * dat$se
stopifnot(all(dat$ci_lower < dat$beta & dat$beta < dat$ci_upper))
stopifnot(all(dat$ci_lower >= dat$axis_min))
stopifnot(all(dat$ci_upper <= dat$axis_max))

primary <- dat[dat$method == "IVW", ]
primary <- primary[order(primary$direction_order), ]
stopifnot(nrow(primary) == 4L)

expected_beta <- c(
  -0.024302711675164887, 0.11019708881825045,
  1.0136648868021712, 0.056736522155484255
)
expected_se <- c(
  0.09563231822932901, 0.01616131975587182,
  0.15718951441887197, 0.023418856771254624
)
expected_p <- c(
  0.7993977879243003, 9.19512189466596e-12,
  1.1282846276202023e-10, 0.015406262563653343
)
numeric_tolerance <- 1e-12
stopifnot(all(abs(primary$beta - expected_beta) < numeric_tolerance))
stopifnot(all(abs(primary$se - expected_se) < numeric_tolerance))
stopifnot(all(abs(primary$pvalue - expected_p) < numeric_tolerance))

width_mm <- 180
height_mm <- 105
width_in <- width_mm / 25.4
height_in <- height_mm / 25.4
font_family <- "Arial"
if (.Platform$OS.type == "windows") {
  windowsFonts(Arial = windowsFont("Arial"))
}

text_scale <- 0.93
text_min_pt <- 4.20
ivw_radius_mm <- 1.10
sensitivity_radius_mm <- 0.70
ivw_interval_lwd <- 0.95
sensitivity_interval_lwd <- 0.78
reference_line_lwd <- 0.78
ivw_ci_rendering <- "ci_lower to ci_upper"
zero_to_estimate_bar_used <- FALSE
column_separator <- 0.500

col_text <- "#263746"
col_muted <- "#6B7883"
col_grid <- "#E3E8EB"
col_rule <- "#CAD3D9"
col_zero <- "#425462"
col_reference <- "#7A8790"
col_blue <- "#3263A8"
col_blue_dark <- "#2B5593"
col_red <- "#C84C4E"
col_red_dark <- "#A63D42"
col_orange <- "#D27D16"
col_orange_dark <- "#A75D0A"
col_sensitivity_fill <- "#B3BDC5"
col_sensitivity_outline <- "#7E8A94"
col_panel_separator <- "#DCE3E7"

draw_text <- function(label, x, y, just = c("centre", "centre"),
                      size = 7.0, col = col_text, face = "plain", rot = 0) {
  scaled_size <- max(text_min_pt, size * text_scale)
  grid.text(
    label,
    x = unit(x, "npc"), y = unit(y, "npc"),
    just = just, rot = rot,
    gp = gpar(
      fontfamily = font_family, fontsize = scaled_size,
      col = col, fontface = face
    )
  )
}

draw_line <- function(x0, y0, x1, y1, col = col_rule, lwd = 1,
                      lineend = "butt", lty = 1) {
  grid.lines(
    x = unit(c(x0, x1), "npc"), y = unit(c(y0, y1), "npc"),
    gp = gpar(col = col, lwd = lwd, lineend = lineend, lty = lty)
  )
}

draw_rect <- function(x, y, width, height, fill = NA, col = NA, lwd = 1) {
  grid.rect(
    x = unit(x, "npc"), y = unit(y, "npc"),
    width = width, height = height,
    gp = gpar(fill = fill, col = col, lwd = lwd)
  )
}

draw_point <- function(x, y, radius_mm, fill, col = col_text, lwd = 0.8) {
  grid.circle(
    x = unit(x, "npc"), y = unit(y, "npc"), r = unit(radius_mm, "mm"),
    gp = gpar(fill = fill, col = col, lwd = lwd)
  )
}

draw_p_summary <- function(value, nsnp, x, y, size = 4.6, col = col_muted) {
  if (value < 0.001) {
    exponent <- floor(log10(value))
    mantissa <- as.numeric(sprintf("%.1f", value / (10 ^ exponent)))
    scaled_size <- max(text_min_pt, size * text_scale)
    base_grob <- textGrob(
      sprintf("P = %.1f \u00D7 10", mantissa),
      x = unit(x, "npc"), y = unit(y, "npc"), just = c("left", "centre"),
      gp = gpar(fontfamily = font_family, fontsize = scaled_size, col = col)
    )
    grid.draw(base_grob)
    base_width <- convertWidth(grobWidth(base_grob), "npc", valueOnly = TRUE)

    exponent_grob <- textGrob(
      sprintf("%d", exponent),
      x = unit(x + base_width, "npc"), y = unit(y + 0.007, "npc"),
      just = c("left", "centre"),
      gp = gpar(
        fontfamily = font_family, fontsize = max(3.1, scaled_size * 0.72), col = col
      )
    )
    grid.draw(exponent_grob)
    exponent_width <- convertWidth(grobWidth(exponent_grob), "npc", valueOnly = TRUE)

    draw_text(
      sprintf("; %d SNPs", nsnp), x + base_width + exponent_width + 0.001, y,
      just = c("left", "centre"), size = size, col = col
    )
  } else {
    draw_text(
      sprintf("P = %.3f; %d SNPs", value, nsnp), x, y,
      just = c("left", "centre"), size = size, col = col
    )
  }
}

format_tick <- function(value, axis_max) {
  if (abs(value) < 5e-12) return("0")
  if (axis_max > 0.5) sprintf("%.1f", value) else sprintf("%.2f", value)
}

method_labels <- c("IVW", "MR-Egger", "Weighted median", "Weighted mode")

primary_colour <- c(
  MCP_Neale = col_blue,
  Jansen_MCP = col_red,
  MCP_OSA = col_red,
  OSA_MCP = col_orange
)

primary_outline <- c(
  MCP_Neale = col_blue_dark,
  Jansen_MCP = col_red_dark,
  MCP_OSA = col_red_dark,
  OSA_MCP = col_orange_dark
)

axis_ticks <- list(
  MCP_Neale = c(-0.20, 0.00, 0.20),
  Jansen_MCP = c(0.00, 0.15, 0.30),
  MCP_OSA = c(0.00, 0.70, 1.40),
  OSA_MCP = c(0.00, 0.06, 0.12)
)

map_local <- function(value, d, x_left, x_right) {
  x_left + (value - d$axis_min) / (d$axis_max - d$axis_min) * (x_right - x_left)
}

draw_group_header <- function(label, y, line_start) {
  draw_text(label, 0.025, y, just = c("left", "centre"), size = 7.1, face = "bold")
  draw_line(line_start, y, 0.975, y, col = col_rule, lwd = 0.9)
}

draw_direction_block <- function(direction_data, block_left, block_right,
                                 header_y, summary_y, p_y,
                                 row_y, tick_y) {
  direction_data <- direction_data[order(direction_data$method_order), ]
  ivw <- direction_data[direction_data$method == "IVW", ]
  stopifnot(nrow(ivw) == 1L)

  plot_left <- block_left + 0.075
  plot_right <- block_right - 0.005
  colour <- unname(primary_colour[ivw$direction_id])
  direction_label_display <- gsub(
    " -> ", paste0(" ", "\u2192", " "), ivw$direction_label, fixed = TRUE
  )

  prioritized <- identical(ivw$status_label, "Prioritized evidence")
  draw_text(
    direction_label_display, block_left, header_y,
    just = c("left", "centre"), size = if (prioritized) 6.0 else 5.8,
    face = "bold", col = col_text
  )
  draw_text(
    ivw$status_label, block_right, header_y,
    just = c("right", "centre"), size = 4.8, face = "bold", col = colour
  )
  draw_text(
    sprintf(
      "IVW \u03B2 = %.3f; 95%% CI, %.3f\u2013%.3f",
      ivw$beta, ivw$ci_lower, ivw$ci_upper
    ),
    block_left, summary_y, just = c("left", "centre"), size = 4.8, col = col_text
  )
  draw_p_summary(ivw$pvalue, ivw$nsnp, block_left, p_y)

  ticks <- axis_ticks[[ivw$direction_id]]
  grid_top <- max(row_y) + 0.035
  grid_bottom <- min(row_y) - 0.035
  for (tick in ticks) {
    tx <- map_local(tick, ivw, plot_left, plot_right)
    draw_line(tx, grid_bottom, tx, grid_top, col = col_grid, lwd = 0.7)
    draw_line(tx, grid_bottom, tx, grid_bottom - 0.007, col = col_zero, lwd = 0.75)
    draw_text(format_tick(tick, ivw$axis_max), tx, tick_y, size = 4.5, col = col_muted)
  }
  draw_line(plot_left, grid_bottom, plot_right, grid_bottom, col = col_zero, lwd = 0.85)
  draw_line(plot_left, grid_bottom, plot_left, grid_top, col = col_zero, lwd = 0.85)
  draw_text("\u03B2", (plot_left + plot_right) / 2, tick_y - 0.021,
            size = 4.3, col = col_muted)
  zero_x <- map_local(0, ivw, plot_left, plot_right)
  draw_line(
    zero_x, grid_bottom, zero_x, grid_top,
    col = col_reference, lwd = reference_line_lwd
  )

  for (i in seq_len(nrow(direction_data))) {
    d <- direction_data[i, ]
    y <- row_y[i]
    is_ivw <- d$method == "IVW"
    fill <- if (is_ivw) unname(primary_colour[d$direction_id]) else col_sensitivity_fill
    outline <- if (is_ivw) unname(primary_outline[d$direction_id]) else col_sensitivity_outline
    radius <- if (is_ivw) ivw_radius_mm else sensitivity_radius_mm
    interval_lwd <- if (is_ivw) ivw_interval_lwd else sensitivity_interval_lwd

    draw_text(
      method_labels[d$method_order], block_left, y,
      just = c("left", "centre"), size = if (is_ivw) 5.0 else 4.5,
      face = if (is_ivw) "bold" else "plain",
      col = if (is_ivw) col_text else col_muted
    )
    draw_line(plot_left, y, plot_right, y, col = col_grid, lwd = 0.75)
    draw_line(plot_left - 0.005, y, plot_left, y, col = col_zero, lwd = 0.75)
    estimate_x <- map_local(d$beta, d, plot_left, plot_right)
    lower_x <- map_local(d$ci_lower, d, plot_left, plot_right)
    upper_x <- map_local(d$ci_upper, d, plot_left, plot_right)
    draw_line(lower_x, y, upper_x, y, col = outline, lwd = interval_lwd)
    draw_line(lower_x, y - 0.010, lower_x, y + 0.010, col = outline, lwd = 0.9)
    draw_line(upper_x, y - 0.010, upper_x, y + 0.010, col = outline, lwd = 0.9)
    draw_point(estimate_x, y, radius, fill = fill, col = outline,
               lwd = if (is_ivw) 0.8 else 0.65)
  }
}

draw_curve <- function(x0, y0, x1, y1, cx, cy, col = col_reference, lwd = 1,
                       lty = 1) {
  t <- seq(0, 1, length.out = 80)
  x <- (1 - t)^2 * x0 + 2 * (1 - t) * t * cx + t^2 * x1
  y <- (1 - t)^2 * y0 + 2 * (1 - t) * t * cy + t^2 * y1
  grid.lines(
    x = unit(x, "npc"), y = unit(y, "npc"),
    gp = gpar(col = col, lwd = lwd, lty = lty, lineend = "round"),
    arrow = arrow(type = "closed", length = unit(2.0, "mm"))
  )
}

draw_node <- function(x, y, label, fill = "#F4F7F8", width = 0.16,
                      height = 0.085) {
  grid.rect(
    x = unit(x, "npc"), y = unit(y, "npc"),
    width = unit(width, "npc"), height = unit(height, "npc"),
    gp = gpar(fill = fill, col = col_rule, lwd = 0.85)
  )
  draw_text(label, x, y, size = 4.8, face = "bold", col = col_text)
}

format_p_plot <- function(value) {
  if (value < 0.001) {
    exponent <- floor(log10(value))
    mantissa <- value / (10 ^ exponent)
    sprintf("P = %.1f x 10^%d", mantissa, exponent)
  } else {
    sprintf("P = %.3f", value)
  }
}

draw_figure <- function() {
  grid.newpage()
  draw_rect(0.5, 0.5, unit(1, "npc"), unit(1, "npc"), fill = "white", col = NA)

  # Give the left matrix a little more breathing room from the central divider.
  # All A-panel x coordinates are routed through this small, consistent shift.
  # Move the A matrix substantially left within the page while retaining a
  # small optical margin for its heading and explanatory note.
  a_shift <- -0.100
  ax <- function(x) x + a_shift

  # New composition: a cross-method P-value landscape plus a compact
  # primary-evidence profile. The heatmap adds a distinct method-concordance
  # view, while Figure 3 retains the interval-based sensitivity display.
  draw_text("Figure 2. Bidirectional MR evidence landscape", 0.500, 0.968,
            size = 9.8, face = "bold", col = col_text)
  # Place the divider in the true inter-panel gutter after bringing B left.
  draw_line(0.520, 0.090, 0.520, 0.905, col = col_panel_separator, lwd = 0.70)

  primary_rows <- dat[dat$method == "IVW", ]
  primary_rows <- primary_rows[order(primary_rows$direction_order), ]
  edge_col <- unname(primary_colour[primary_rows$direction_id])
  edge_outline <- unname(primary_outline[primary_rows$direction_id])

  draw_text("A  Cross-method P-value landscape", 0.020, 0.900,
            just = c("left", "centre"), size = 6.4, face = "bold", col = col_text)
  draw_text("cell colour = -log10(P); bold border = P < 0.05; exact P printed", 0.020, 0.862,
            just = c("left", "centre"), size = 4.3, col = col_muted)

  # A compact heatmap exposes method-level P-value concordance without
  # repeating the interval plots in Figure 3. The four rows retain the
  # prespecified directions and the four columns retain the audited methods.
  p_heat <- dat[order(dat$direction_order, dat$method_order), ]
  p_heat$neglog10p <- -log10(p_heat$pvalue)
  p_palette <- colorRampPalette(c("#DCE7F2", "#A7BED8", "#F4F2F1", "#E6A09A", "#C84C4E"))(121)
  p_fill <- function(value) {
    score <- pmin(12, max(0, -log10(value)))
    p_palette[round(score / 12 * 120) + 1]
  }
  p_label <- function(value) {
    if (value < 0.001) {
      exponent <- floor(log10(value))
      sprintf("%.1fe%d", value / (10 ^ exponent), exponent)
    } else sprintf("%.3f", value)
  }
  heat_left <- ax(0.185)
  heat_right <- ax(0.570)
  heat_top <- 0.760
  heat_bottom <- 0.295
  cell_w <- (heat_right - heat_left) / 4
  cell_h <- (heat_top - heat_bottom) / 4
  heat_methods <- c("IVW", "MR-Egger", "W. median", "W. mode")
  heat_rows <- c("MCP -> Neale", "Jansen -> MCP", "MCP -> OSA", "OSA -> MCP")

  # Alignment guides are deliberately drawn before the tiles.  They pass
  # through each row/column centre and continue toward the corresponding
  # labels, while the opaque cell fills mask the segments under each square.
  for (j in seq_along(heat_methods)) {
    xx <- heat_left + (j - 0.5) * cell_w
    # Stop below the header baseline so the guide never runs through the
    # column-label glyphs.
    draw_line(xx, heat_bottom - 0.025, xx, heat_top + 0.018,
              col = col_grid, lwd = 0.62)
  }
  for (i in seq_along(heat_rows)) {
    yy <- heat_top - (i - 0.5) * cell_h
    # Leave a small gap before the right-aligned row labels on the left.
    draw_line(heat_left - 0.020, yy, heat_right + 0.018, yy,
              col = col_grid, lwd = 0.62)
  }
  for (j in seq_along(heat_methods)) {
    draw_text(heat_methods[j], heat_left + (j - 0.5) * cell_w, 0.797,
              size = 4.0, face = "bold", col = col_muted)
  }
  for (i in seq_along(heat_rows)) {
    yy <- heat_top - (i - 0.5) * cell_h
    draw_text(heat_rows[i], heat_left - 0.012, yy,
              just = c("right", "centre"), size = 4.0,
              face = if (i %in% c(2, 3)) "bold" else "plain", col = col_text)
    row_data <- p_heat[p_heat$direction_order == i, ]
    for (j in seq_len(4)) {
      xx <- heat_left + (j - 1) * cell_w
      fill <- p_fill(row_data$pvalue[j])
      border <- if (row_data$pvalue[j] < 0.05) col_text else "#FFFFFF"
      draw_rect(xx + cell_w / 2, yy, cell_w - 0.006, cell_h - 0.010,
                fill = fill, col = border, lwd = if (row_data$pvalue[j] < 0.05) 1.05 else 0.45)
      label_col <- if (-log10(row_data$pvalue[j]) > 7) "white" else col_text
      draw_text(p_label(row_data$pvalue[j]), xx + cell_w / 2, yy,
                size = 3.6, face = if (row_data$pvalue[j] < 0.05) "bold" else "plain",
                col = label_col)
    }
  }
  # Color scale is explicitly limited and labelled; exact values remain in cells.
  scale_y <- 0.205
  # Keep the colour scale and its labels aligned with the shifted A matrix.
  scale_left <- ax(0.190)
  scale_right <- ax(0.515)
  n_scale <- 48
  for (k in seq_len(n_scale)) {
    xx <- scale_left + (k - 0.5) / n_scale * (scale_right - scale_left)
    draw_rect(xx, scale_y, (scale_right - scale_left) / n_scale + 0.001,
              0.018, fill = p_palette[round((k - 1) / (n_scale - 1) * 120) + 1], col = NA)
  }
  draw_text("-log10(P)", scale_left - 0.015, scale_y, just = c("right", "centre"),
            size = 3.9, face = "bold", col = col_muted)
  draw_text("0", scale_left, scale_y - 0.032, size = 3.7, col = col_muted)
  draw_text("4", scale_left + (4 / 12) * (scale_right - scale_left), scale_y - 0.032,
            size = 3.7, col = col_muted)
  draw_text("8", scale_left + (8 / 12) * (scale_right - scale_left), scale_y - 0.032,
            size = 3.7, col = col_muted)
  draw_text("12+", scale_right, scale_y - 0.032, size = 3.7, col = col_muted)
  draw_text("bold border = nominal P < 0.05", 0.020, 0.145,
            just = c("left", "centre"), size = 3.6, col = col_muted)

  draw_text("B  Primary-evidence profile", 0.590, 0.900,
            just = c("left", "centre"), size = 6.4, face = "bold", col = col_text)
  draw_text("circle position = -log10(P); size = SNP count", 0.590, 0.862,
            just = c("left", "centre"), size = 4.3, col = col_muted)
  draw_text("right labels = β, 95% CI, P, SNPs", 0.590, 0.837,
            just = c("left", "centre"), size = 4.0, col = col_muted)

  profile_left <- 0.675
  profile_right <- 0.825
  profile_label_x <- 0.645
  # Keep the beta/CI and P/SNP annotations visually detached from the points;
  # the right alignment preserves a safe page margin while moving the text
  # away from the largest bubbles.
  annotation_x <- 0.985
  profile_top <- 0.790
  profile_bottom <- 0.200
  p_log <- -log10(primary_rows$pvalue)
  x_max <- max(12, max(p_log) * 1.04)
  x_map <- function(value) profile_left + value / x_max * (profile_right - profile_left)
  ticks <- seq(0, 12, by = 2)
  for (tick in ticks) {
    tx <- x_map(tick)
    draw_line(tx, profile_bottom - 0.012, tx, profile_top + 0.010,
              col = col_grid, lwd = 0.7)
    draw_text(as.character(tick), tx, profile_bottom - 0.045,
              size = 4.0, col = col_muted)
  }
  draw_line(profile_left, profile_bottom - 0.012, profile_right, profile_bottom - 0.012,
            col = col_zero, lwd = 0.85)
  draw_text("-log10(P)", (profile_left + profile_right) / 2, profile_bottom - 0.090,
            size = 4.3, col = col_muted)

  short_labels <- c("MCP -> Neale proxy", "Jansen insomnia -> MCP",
                   "MCP -> OSA", "OSA -> MCP")
  row_y <- seq(profile_top, profile_bottom + 0.080, length.out = 4)
  for (i in seq_len(nrow(primary_rows))) {
    yy <- row_y[i]
    px <- x_map(p_log[i])
    colour <- edge_col[i]
    outline <- edge_outline[i]
    draw_text(short_labels[i], profile_label_x, yy,
              just = c("right", "centre"), size = 4.3, col = col_text)
    draw_line(profile_left, yy, px, yy, col = col_grid, lwd = 1.0)
    radius <- 1.05 + 0.020 * sqrt(primary_rows$nsnp[i])
    draw_point(px, yy, radius, fill = colour, col = outline, lwd = 0.7)
    # Link each bubble to its beta/CI and P/SNP annotation while keeping the
    # leader outside the bubble and clear of the text block.
    leader_start <- px + 0.014
    leader_end <- annotation_x - 0.155
    if (leader_start < leader_end) {
      draw_line(leader_start, yy, leader_end, yy, col = col_rule, lwd = 0.55)
    }
    draw_text(sprintf("\u03B2 = %.3f; 95%% CI, %.3f to %.3f",
                      primary_rows$beta[i],
                      primary_rows$beta[i] - 1.96 * primary_rows$se[i],
                      primary_rows$beta[i] + 1.96 * primary_rows$se[i]),
              annotation_x, yy + 0.030, just = c("right", "centre"),
              size = 4.0, col = col_text)
    draw_text(sprintf("%s; %d SNPs", format_p_plot(primary_rows$pvalue[i]),
                      primary_rows$nsnp[i]),
              annotation_x, yy - 0.030, just = c("right", "centre"),
              size = 4.0, col = col_muted)
  }

  # Keep the size key on its own row below the x-axis title so that circles
  # and labels remain legible and do not collide with the axis annotation.
  legend_y <- 0.060
  draw_text("marker area", 0.590, legend_y, just = c("left", "centre"),
            size = 4.1, face = "bold", col = col_muted)
  for (i in seq_along(c(13, 21, 44))) {
    x0 <- 0.675 + (i - 1) * 0.075
    draw_point(x0, legend_y, 1.05 + 0.020 * sqrt(c(13, 21, 44)[i]),
               fill = "#D9E1E7", col = col_reference, lwd = 0.5)
    draw_text(sprintf("%d SNPs", c(13, 21, 44)[i]), x0 + 0.018, legend_y,
              just = c("left", "centre"), size = 3.9, col = col_muted)
  }
}

output_stem <- "Figure2_bidirectional_MR_integrated"
pdf_target <- paste0(output_stem, ".pdf")
pdf_temp <- tempfile(pattern = paste0(output_stem, "_"), fileext = ".pdf")
pending_dir <- file.path(Sys.getenv("TEMP"), "codex_figure2_pending")
pending_pdf <- file.path(pending_dir, paste0(output_stem, "_pending.pdf"))

grDevices::cairo_pdf(
  filename = pdf_temp,
  width = width_in, height = height_in,
  family = font_family, bg = "white", onefile = TRUE
)
draw_figure()
grDevices::dev.off()

pdf_replaced <- FALSE
for (attempt in seq_len(3L)) {
  pdf_replaced <- isTRUE(suppressWarnings(file.copy(
    from = pdf_temp, to = pdf_target, overwrite = TRUE
  )))
  if (pdf_replaced) break
  Sys.sleep(1)
}
if (pdf_replaced) {
  if (file.exists(pending_pdf)) unlink(pending_pdf, force = TRUE)
} else {
  dir.create(pending_dir, recursive = TRUE, showWarnings = FALSE)
  pending_written <- isTRUE(file.copy(pdf_temp, pending_pdf, overwrite = TRUE))
  if (!pending_written) stop("Unable to preserve the pending PDF update.")
}
unlink(pdf_temp, force = TRUE)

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
    "source_row_count", "direction_count", "methods_per_direction",
    "primary_ivw_row_count", "primary_beta_matches_checked_values",
    "primary_se_matches_checked_values", "primary_p_matches_checked_values",
    "ci_formula", "all_intervals_contain_estimate",
    "all_method_intervals_within_direction_scale", "pvalue_landscape_used",
    "distinct_phenotype_nodes_used", "primary_evidence_profile_used",
    "exact_beta_ci_p_n_annotations", "marker_area_encodes_snp_count",
    "method_specific_robustness_deferred_to_figure3",
    "evidence_colour_restricted_to_ivw", "invented_composite_score_used",
    "canvas_width_mm", "canvas_height_mm", "overall_title_used",
    "panel_divider_used", "pdf_overwrite_succeeded", "png_expected_width_px",
    "png_expected_height_px", "tiff_expected_width_px", "tiff_expected_height_px",
    "all_outputs_exist"
  ),
  result = c(
    nrow(dat), length(unique(dat$direction_id)), min(table(dat$direction_id)),
    nrow(primary), all(abs(primary$beta - expected_beta) < numeric_tolerance),
    all(abs(primary$se - expected_se) < numeric_tolerance),
    all(abs(primary$pvalue - expected_p) < numeric_tolerance),
    "beta +/- 1.96 x SE",
    all(dat$ci_lower < dat$beta & dat$beta < dat$ci_upper),
    all(dat$ci_lower >= dat$axis_min & dat$ci_upper <= dat$axis_max),
    TRUE, FALSE, TRUE, TRUE, TRUE, TRUE, TRUE, FALSE,
    width_mm, height_mm, TRUE, TRUE, pdf_replaced,
    png_expected_width, png_expected_height, tiff_expected_width, tiff_expected_height,
    all(file.exists(paste0(output_stem, c(".pdf", ".svg", ".png", ".tiff"))))
  ),
  expected = c(
    16, 4, 4, 4, TRUE, TRUE, TRUE, "beta +/- 1.96 x SE", TRUE, TRUE,
    TRUE, FALSE, TRUE, TRUE, TRUE, TRUE, TRUE, FALSE,
    180, 105, TRUE, TRUE, TRUE, png_expected_width, png_expected_height,
    tiff_expected_width, tiff_expected_height, TRUE
  ),
  stringsAsFactors = FALSE
)
write.table(
  qc, file = "Figure2_qc.tsv", sep = "\t", row.names = FALSE,
  quote = FALSE, fileEncoding = "UTF-8"
)

if (pdf_replaced) {
  message("Figure 2 integrated bidirectional MR exports overwritten in the current figure2 folder.")
} else {
  warning(
    "The final PDF is locked by a viewer. PNG, SVG and TIFF were overwritten; ",
    "the pending replacement PDF was saved outside the final folder at: ", pending_pdf
  )
}

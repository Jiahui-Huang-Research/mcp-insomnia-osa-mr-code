# Unmodified functions deparsed from installed RadialMR 1.2.4. Original authors: Wes Spiller, Jack Bowden, Tom Palmer. GPL-3.
ivw_radial <- function (r_input, alpha, weights, tol, summary) 
{
    if (length(class(r_input)) == 1 && is.data.frame(r_input)) {
        cnamesneed <- c("beta.exposure", "beta.outcome", "se.exposure", "se.outcome", "SNP", "mr_keep")
        for (i in seq_along(cnamesneed)) {
            if (!(cnamesneed[i] %in% colnames(r_input))) {
                stop(paste("This data.frame does not have the required column", cnamesneed[i]))
            }
        }
        r_input <- tsmr_to_rmr_format(r_input)
    }
    if ("MRInput" %in% class(r_input)) {
        r_input <- mrinput_to_rmr_format(r_input)
    }
    if (!("rmr_format" %in% class(r_input))) {
        stop("The class of the data object must be \"rmr_format\", please resave the object with the output of format_radial().")
    }
    if (missing(alpha)) {
        alpha <- 0.05
        warning("Significance threshold for outlier detection not specified: Adopting a 95% threshold")
    }
    if (missing(weights)) {
        weights <- 3
        warning("Weights not specified: Adopting modified second-order weights")
    }
    if (missing(tol)) {
        tol <- 1e-05
    }
    if (missing(summary)) {
        summary <- TRUE
    }
    Outliers <- NULL
    Ratios <- r_input[, 3]/r_input[, 2]
    Fstat <- r_input[, 2]^2/r_input[, 4]^2
    mf <- mean(Fstat)
    if (weights == 1) {
        W <- ((r_input[, 2]^2)/(r_input[, 5]^2))
    }
    if (weights == 2) {
        W <- ((r_input[, 5]^2/r_input[, 2]^2) + ((r_input[, 3]^2 * r_input[, 4]^2)/r_input[, 2]^4))^-1
    }
    if (weights == 3) {
        W <- ((r_input[, 2]^2)/(r_input[, 5]^2))
    }
    Wj <- sqrt(W)
    BetaWj <- Ratios * Wj
    IVW.Model <- stats::lm(BetaWj ~ -1 + Wj)
    EstimatesIVW <- summary(IVW.Model)
    IVW.Slope <- EstimatesIVW$coefficients[1]
    IVW.SE <- EstimatesIVW$coefficients[2]
    IVW_CI <- stats::confint(IVW.Model)
    DF <- length(r_input[, 1]) - 1
    Qj <- W * (Ratios - IVW.Slope)^2
    Total_Q <- sum(Qj)
    Total_Q_chi <- stats::pchisq(Total_Q, length(r_input[, 2]) - 1, lower.tail = FALSE)
    if (weights == 3) {
        W <- ((r_input[, 5]^2 + (IVW.Slope^2 * r_input[, 4]^2))/r_input[, 2]^2)^-1
        Wj <- sqrt(W)
        BetaWj <- Ratios * Wj
        IVW.Model <- stats::lm(BetaWj ~ -1 + Wj)
        EstimatesIVW <- summary(IVW.Model)
        IVW.Slope <- EstimatesIVW$coefficients[1]
        IVW.SE <- EstimatesIVW$coefficients[2]
        IVW_CI <- stats::confint(IVW.Model)
        Qj <- W * (Ratios - IVW.Slope)^2
        Total_Q <- sum(Qj)
        Total_Q_chi <- stats::pchisq(Total_Q, length(r_input[, 2]) - 1, lower.tail = FALSE)
    }
    iterative_ivw <- function(int.tol) {
        Diff <- 1
        Bhat1.Iterative <- 0
        count <- 0
        while (Diff >= int.tol) {
            W <- 1/(r_input[, 5]^2/r_input[, 2]^2 + (Bhat1.Iterative^2) * r_input[, 4]^2/r_input[, 2]^2)
            Wj <- sqrt(W)
            BetaWj <- Ratios * Wj
            new.IVW.Model <- stats::lm(BetaWj ~ -1 + Wj)
            new.EstimatesIVW <- summary(new.IVW.Model)
            new.IVW.Slope <- new.EstimatesIVW$coefficients[1]
            new.IVW.SE <- new.EstimatesIVW$coefficients[2]
            new.IVW_CI <- stats::confint(new.IVW.Model)
            new.Qj <- W * (Ratios - new.IVW.Slope)^2
            new.Total_Q <- sum(new.Qj)
            new.Total_Q_chi <- stats::pchisq(new.Total_Q, length(r_input[, 2]) - 1, lower.tail = FALSE)
            Diff <- abs(Bhat1.Iterative - new.IVW.Slope)
            Bhat1.Iterative <- new.IVW.Slope
            Bhat1.SE <- new.IVW.SE
            Bhat1.CI <- new.IVW_CI
            Bhat1.t <- new.EstimatesIVW$coefficients[1, 3]
            Bhat1.p <- new.EstimatesIVW$coefficients[1, 4]
            count <- count + 1
        }
        It.Dat <- data.frame(Bhat1.Iterative, Bhat1.SE, Bhat1.t, Bhat1.p)
        multi_return2 <- function() {
            Out_list2 <- list(It.Res = It.Dat, count = count, It.CI = new.IVW_CI)
            return(Out_list2)
        }
        OUT2 <- multi_return2()
    }
    Bhat1.Iterative <- iterative_ivw(tol)
    PL2 = function(a) {
        b = a[1]
        w = 1/((phi) * r_input[, 5]^2/r_input[, 2]^2 + (b^2) * r_input[, 4]^2/r_input[, 2]^2)
        q = sum(w * (Ratios - b)^2)
    }
    PLfunc = function(a) {
        phi = a[1]
        PL2 = function(a) {
            beta = a[1]
            w = 1/(phi * r_input[, 5]^2/r_input[, 2]^2 + (beta^2) * r_input[, 4]^2/r_input[, 2]^2)
            q = (sum(w * (Ratios - beta)^2))
        }
        b = stats::optimize(PL2, interval = c(lb, ub))$minimum
        w = 1/(phi * r_input[, 5]^2/r_input[, 2]^2 + (b^2) * r_input[, 4]^2/r_input[, 2]^2)
        q = (sum(w * (Ratios - b)^2) - DF)^2
    }
    BootVar = function(sims = 1000) {
        B = NULL
        pp = NULL
        bxg_all = r_input[, 2]
        byg_all = r_input[, 3]
        seX_all = r_input[, 4]
        seY_all = r_input[, 5]
        L = length(bxg_all)
        for (hh in 1:sims) {
            valid = FALSE
            for (attempt in 1:1000) {
                choice = sample(seq(1, L), L, replace = TRUE)
                bxg = bxg_all[choice]
                seX = seX_all[choice]
                byg = byg_all[choice]
                seY = seY_all[choice]
                Ratios = byg/bxg
                W1 = 1/(seY^2/bxg^2)
                BIVw1 = Ratios * sqrt(W1)
                sW1 = sqrt(W1)
                IVWfitR1 = summary(stats::lm(BIVw1 ~ -1 + sW1))
                phi_IVW1 = IVWfitR1$sigma^2
                W2 = 1/(seY^2/bxg^2 + (byg^2) * seX^2/bxg^4)
                BIVw2 = Ratios * sqrt(W2)
                sW2 = sqrt(W2)
                IVWfitR2 = summary(stats::lm(BIVw2 ~ -1 + sW2))
                phi_IVW2 = IVWfitR2$sigma^2
                phi_IVW2 = max(1, phi_IVW2)
                phi_IVW1 = max(1, phi_IVW1)
                lb = IVWfitR1$coef[1] - 10 * IVWfitR1$coef[2]
                ub = IVWfitR1$coef[1] + 10 * IVWfitR1$coef[2]
                if (is.finite(lb) && is.finite(ub) && lb < ub) {
                  valid = TRUE
                  break
                }
            }
            if (!valid) {
                B[hh] = IVWfitR1$coef[1]
                next
            }
            PL2 = function(a) {
                b = a[1]
                w = 1/((phi) * seY^2/bxg^2 + (b^2) * seX^2/bxg^2)
                q = sum(w * (Ratios - b)^2)
            }
            PLfunc = function(a) {
                phi = a[1]
                PL2 = function(a) {
                  beta = a[1]
                  w = 1/(phi * seY^2/bxg^2 + (beta^2) * seX^2/bxg^2)
                  q = (sum(w * (Ratios - beta)^2))
                }
                b = stats::optimize(PL2, interval = c(lb, ub))$minimum
                w = 1/(phi * seY^2/bxg^2 + (b^2) * seX^2/bxg^2)
                q = (sum(w * (Ratios - b)^2) - DF)^2
            }
            phi = stats::optimize(PLfunc, interval = c(phi_IVW2, phi_IVW1 + 0.001))$minimum
            B[hh] = stats::optimize(PL2, interval = c(lb, ub))$minimum
        }
        se = stats::sd(B)
        mB = mean(B)
        return(list(mB = mB, se = se))
    }
    CIfunc = function() {
        z = stats::qt(df = DF, 0.975)
        z2 = 2 * (1 - stats::pnorm(z))
        PL3 = function(a) {
            b = a[1]
            w = 1/(r_input[, 5]^2/r_input[, 2]^2 + (b^2) * r_input[, 4]^2/r_input[, 2]^2)
            q = (sum(w * (Ratios - b)^2) - stats::qchisq(1 - z2, DF))^2
        }
        lb = Bhat - 10 * SE
        ub = Bhat + 10 * SE
        low = stats::optimize(PL3, interval = c(lb, Bhat))$minimum
        high = stats::optimize(PL3, interval = c(Bhat, ub))$minimum
        CI = c(low, high)
        return(list(CI = CI))
    }
    phi = 1
    Bhat = stats::optimize(PL2, interval = c(-2, 2))$minimum
    W = 1/(r_input[, 5]^2/r_input[, 2]^2 + (Bhat^2) * r_input[, 4]^2/r_input[, 2]^2)
    SE = sqrt(1/sum(W))
    FCI = CIfunc()
    QIVW = sum(W * (Ratios - Bhat)^2)
    Qp = 1 - stats::pchisq(QIVW, DF)
    Qind = W * (Ratios - Bhat)^2
    ExactQ = c(QIVW, Qp)
    ExactQind = Qind
    FE_EXACT = t(c(Bhat, SE, Bhat/SE, 2 * (1 - stats::pt(abs(Bhat/SE), DF))))
    FE_EXACT <- data.frame(FE_EXACT)
    names(FE_EXACT) <- c("Estimate", "Std.Error", "t value", "Pr(>|t|)")
    BIVW1 = Ratios * sqrt(1/(r_input[, 5]^2/r_input[, 2]^2))
    IVWfit1 = summary(stats::lm(BIVW1 ~ -1 + sqrt(1/(r_input[, 5]^2/r_input[, 2]^2))))
    phi_IVW1 = IVWfit1$sigma^2
    BIVW2 <- Ratios * sqrt(1/(r_input[, 5]^2/r_input[, 2]^2 + (r_input[, 3]^2) * r_input[, 4]^2/r_input[, 
        2]^4))
    IVWfit2 = summary(stats::lm(BIVW2 ~ -1 + sqrt(1/(r_input[, 5]^2/r_input[, 2]^2 + (r_input[, 3]^2) * 
        r_input[, 4]^2/r_input[, 2]^4))))
    phi_IVW2 = IVWfit2$sigma^2
    phi_IVW2 = max(1, phi_IVW2)
    phi_IVW1 = max(1, phi_IVW1) + 0.001
    lb = Bhat - 10 * SE
    ub = Bhat + 10 * SE
    phi = stats::optimize(PLfunc, interval = c(phi_IVW2, phi_IVW1))$minimum
    Bhat = stats::optimize(PL2, interval = c(lb, ub))$minimum
    Boot = BootVar()
    SE = Boot$se
    RCI = Bhat + c(-1, 1) * stats::qt(df = DF, 0.975) * SE
    RE_EXACT = t(c(Bhat, SE, Bhat/SE, 2 * (1 - stats::pt(abs(Bhat/SE), DF))))
    RE_EXACT <- data.frame(RE_EXACT)
    names(RE_EXACT) <- c("Estimate", "Std.Error", "t value", "Pr(>|t|)")
    Qj_Chi <- stats::pchisq(Qj, 1, lower.tail = FALSE)
    r_input$Qj <- Qj
    r_input$Qj_Chi <- Qj_Chi
    Out_Indicator <- as.integer(Qj_Chi < alpha)
    r_input$Outliers <- factor(Out_Indicator)
    levels(r_input$Outliers)[levels(r_input$Outliers) == "0"] <- "Variant"
    levels(r_input$Outliers)[levels(r_input$Outliers) == "1"] <- "Outlier"
    if (sum(Out_Indicator) == 0) {
        outlier_status <- "No significant outliers"
        outtab <- "No significant outliers"
    }
    if (sum(Out_Indicator) > 0) {
        outlier_status <- "Outliers detected"
        Out_Dat <- subset(r_input, Outliers == "Outlier")
        outtab <- data.frame(Out_Dat[, 1], Out_Dat$Qj, Out_Dat$Qj_Chi)
        colnames(outtab) = c("SNP", "Q_statistic", "p.value")
    }
    Sum.Dat <- data.frame(stats::coef(EstimatesIVW))
    names(Sum.Dat) <- c("Estimate", "Std.Error", "t value", "Pr(>|t|)")
    names(Bhat1.Iterative$It.Res) <- names(Sum.Dat)
    combined.dat <- (rbind(Sum.Dat, Bhat1.Iterative$It.Res))
    combined.dat <- rbind(combined.dat, FE_EXACT)
    combined.dat <- rbind(combined.dat, RE_EXACT)
    for (i in 1:3) {
        combined.dat[i, 4] <- 2 * stats::pnorm(abs(combined.dat[i, 1]/combined.dat[i, 2]), lower.tail = FALSE)
    }
    row.names(combined.dat) <- c("Effect", "Iterative", "Exact (FE)", "Exact (RE)")
    if (weights == 1) {
        row.names(combined.dat)[1] <- "Effect (1st)"
    }
    if (weights == 2) {
        row.names(combined.dat)[1] <- "Effect (2nd)"
    }
    if (weights == 3) {
        row.names(combined.dat)[1] <- "Effect (Mod.2nd)"
    }
    if (summary == TRUE) {
        cat("\n")
        cat("Radial IVW\n")
        cat("\n")
        print(combined.dat)
        cat("\n")
        cat("\nResidual standard error:", round(EstimatesIVW$sigma, 3), "on", EstimatesIVW$df[2], "degrees of freedom")
        cat("\n")
        cat(paste(c("\nF-statistic:", " on", " and"), round(EstimatesIVW$fstatistic, 2), collapse = ""), 
            "DF, p-value:", format.pval(stats::pf(EstimatesIVW$fstatistic[1L], EstimatesIVW$fstatistic[2L], 
                EstimatesIVW$fstatistic[3L], lower.tail = FALSE), digits = 3))
        cat("\n")
        cat("Q-Statistic for heterogeneity:", Total_Q, "on", length(r_input[, 2]) - 1, "DF", ",", "p-value:", 
            Total_Q_chi)
        cat("\n")
        cat("\n", outlier_status, "\n")
        cat("Number of iterations =", Bhat1.Iterative$count)
        cat("\n")
    }
    out_data <- data.frame(r_input[, 1], r_input[, 6], r_input[, 7], r_input[, 8])
    out_data$Wj <- Wj
    out_data$BetaWj <- BetaWj
    out_data <- out_data[c(1, 5, 6, 2, 3, 4)]
    names(out_data) <- c("SNP", "Wj", "BetaWj", "Qj", "Qj_Chi", "Outliers")
    multi_return <- function() {
        Out_list <- list(coef = combined.dat, qstatistic = Total_Q, df = length(r_input[, 2]) - 1, outliers = outtab, 
            data = out_data, confint = stats::confint(IVW.Model), it.coef = combined.dat[2, ], fe.coef = combined.dat[3, 
                ], re.coef = combined.dat[4, 1], it.confint = Bhat1.Iterative$It.CI, fe.confint = FCI$CI, 
            re.confint = RCI, meanF = mf)
        class(Out_list) <- "IVW"
        return(Out_list)
    }
    OUT <- multi_return()
}
format_radial <- function (BXG, BYG, seBXG, seBYG, RSID) 
{
    if (missing(RSID)) {
        RSID <- seq(from = 1, to = length(BYG), by = 1)
        warning("Missing SNP IDs; Generating placeholder values")
    }
    fdat <- data.frame(RSID, BXG, BYG, seBXG, seBYG)
    names(fdat) <- c("SNP", "beta.exposure", "beta.outcome", "se.exposure", "se.outcome")
    class(fdat) <- append(class(fdat), "rmr_format")
    return(fdat)
}

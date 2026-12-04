# Run from repository root, after generating reports/estimates.csv.
# Compare the ratio estimator and Taylor SE to R survey independently.
suppressPackageStartupMessages(library(survey))
options(survey.lonely.psu='fail')
x <- read.csv('data/demo.csv', stringsAsFactors=FALSE)
py <- read.csv('reports/estimates.csv', stringsAsFactors=FALSE)
for (g in py$domain) {
  keep <- !is.na(x$outcome) & (g == 'All' | x$group == g)
  x$den <- as.numeric(keep)
  x$num <- ifelse(keep, x$outcome, 0)
  d <- svydesign(ids=~psu, strata=~stratum, weights=~weight, data=x, nest=TRUE)
  fit <- svyratio(~num, ~den, d)
  est <- as.numeric(coef(fit)); se <- as.numeric(SE(fit))
  active <- unique(x[keep,c('stratum','psu')])
  df <- nrow(active)-length(unique(active$stratum))
  ci <- est + c(-1,1)*qt(.975,df)*se
  actual <- c(est,se,ci,df,degf(d))
  expected <- as.numeric(unlist(py[py$domain==g,c('estimate','se','ci_low','ci_high','df','design_df')],use.names=FALSE))
  stopifnot(length(actual)==length(expected), all(abs(actual-expected)<1e-8))
  cat(sprintf('%s: R and Python agree (estimate %.8f, SE %.8f, df %d)\n',g,est,se,df))
}

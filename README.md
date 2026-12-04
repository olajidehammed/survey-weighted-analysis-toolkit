# Survey-Weighted Analysis Toolkit

A focused Python implementation of weighted means and proportions for stratified, clustered surveys, with first-stage Taylor linearization, t-Wald confidence intervals, domain analysis and reproducible checks against R's `survey` package. This is a portfolio and learning prototype, not a general-purpose survey statistics library.

## Reproduce the demonstration

Python 3.11+ and SciPy. Run from the repository root:

```bash
python -m pip install -r requirements.txt
python generate_data.py
python -m unittest discover -s tests -v
python run_analysis.py data/demo.csv --out reports
# Optional: continuous outcome rather than a binary proportion
# python run_analysis.py your_data.csv --mean --out reports
```

Open `docs/index.html` for the bundled static demonstration, or `reports/index.html` for a new analysis. The CSV and JSON outputs include sample counts, estimates, standard errors, confidence bounds, degrees of freedom and diagnostic warnings. Enable GitHub Pages from `main` and `/docs` for the demonstration only. Never place real restricted records or confidential outputs in public GitHub repositories.

## Input schema

| Column | Meaning |
|---|---|
| id | Nonempty unique record ID |
| stratum | Sampling stratum identifier |
| psu | Primary sampling unit identifier, nested within stratum |
| weight | Finite, strictly positive final analysis weight |
| group | Nonempty domain label (All is reserved by the report CLI) |
| outcome | 0/1 for prevalence, finite numeric for mean, blank for missing |

All input rows must belong to the intended survey design and have valid design information. The program rejects empty designs, singleton strata, duplicate IDs, malformed rows and invalid weights/outcomes. It does not infer weights, recode invalid data or silently discard invalid design records. The demo includes 960 entirely fictional records, six strata and 24 PSUs, with repeated local PSU IDs across strata. It is not a model of any actual survey.

## Method

For a domain indicator `d` (1 for in-domain, nonmissing observations; 0 otherwise), the ratio estimate is

```
p = sum(w_i * d_i * y_i) / sum(w_i * d_i)
U_hj = sum_in_PSU(w_i * d_i * (y_i - p)) / sum(w_i * d_i)
V = sum_h [m_h/(m_h-1) * sum_j (U_hj - mean_j(U_hj))^2]
SE = sqrt(V)
```

Here `m_h` is the number of sampled PSUs in stratum h. All design PSUs are retained, including those with zero domain contributions. This is the first-stage with-replacement approximation (no finite population correction). The 95% interval is `p ± t_(.975, df) * SE`. The interval uses the number of PSUs represented by valid domain observations minus the number of represented strata, while variance calculation retains the full design. The full-design degrees of freedom are also reported. This domain-df convention is explicit; other software may use a different convention.

For binary outcomes, estimates are proportions on the 0–1 scale. Intervals are not clipped to [0,1]; warnings identify bounds outside this range and zero variance. If domain degrees of freedom are zero, no interval is provided. Very small df, extreme prevalence, and sparse domains require alternative methods or expert review. Missing outcomes are excluded from the ratio, not treated as zero; complete-case analysis does not correct nonresponse bias.

## Example results (synthetic)

| Domain | Valid n | Weighted proportion | SE | 95% CI |
|---|---:|---:|---:|---|
| All | 892 | 26.84% | 1.38 pp | 23.94–29.75% |
| Rural | 434 | 26.34% | 2.24 pp | 21.63–31.05% |
| Urban | 458 | 27.46% | 1.65 pp | 23.99–30.94% |

All three domains have 18 degrees of freedom in this example. These differences are descriptive; no contrast test is implemented.

## Validation

Fourteen Python unit tests include hand-calculated equal/unequal-weight variances, a domain with an empty PSU, scale invariance, nested PSU identifiers, missing outcomes, continuous means and invalid input. They passed locally. The GitHub Actions workflow is configured to rerun tests, regenerate the fixed-seed dataset and compare the demonstration's estimates, standard errors, confidence bounds and degrees of freedom with independent `survey::svyratio` results in R.

To run the R comparison manually, install R and its `survey` package, run the Python report command above, then:

```bash
Rscript validation/compare_r.R
```

**R comparison status at initial build: not executed locally (R unavailable).** Do not claim cross-software agreement until the CI job succeeds. R comparison covers the three synthetic binary-outcome estimates only, not every supported input configuration.

## Scope and limitations

No survey regression, hypothesis tests, replicate weights, calibration, multiple imputation, finite population correction or multi-stage variance beyond the first-stage approximation. Sampling design and correct weights must be supplied by the analyst. The package cannot establish representativeness or causal effects. Review domain eligibility and outcome definitions independently before use. AI coding assistance was used; this implementation is intended for learning, review and further validation. See LICENSE when supplied by the repository owner.

## Methodological references

- CDC/NCHS, NHANES variance estimation tutorial: https://wwwn.cdc.gov/nchs/nhanes/tutorials/varianceestimation.aspx
- CDC/NCHS, NHANES software tips: https://wwwn.cdc.gov/nchs/nhanes/tutorials/softwaretips.aspx
- R `survey` reference manual, `svyratio`, `svyrecvar`, `degf`: https://r-forge.r-universe.dev/survey/doc/manual.html

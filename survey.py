"""First-stage with-replacement Taylor variance for weighted means and proportions."""
import csv
import math
from collections import defaultdict
from pathlib import Path
from scipy.stats import t


def read_rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        required = {'id', 'stratum', 'psu', 'weight', 'group', 'outcome'}
        if not reader.fieldnames or not required <= set(reader.fieldnames):
            raise ValueError('Required columns: ' + ', '.join(sorted(required)))
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError('Duplicate CSV headers')
        rows = []
        for r in reader:
            if None in r or any(v is None for v in r.values()):
                raise ValueError('Malformed CSV row')
            rows.append(dict(id=r['id'].strip(), stratum=r['stratum'].strip(),
                psu=r['psu'].strip(), weight=float(r['weight']), group=r['group'].strip(),
                outcome=None if not r['outcome'].strip() else float(r['outcome'])))
        return rows


def estimate(rows, domain=None, binary=True, confidence=.95):
    """Ratio estimator; preserve all design PSUs, including zero domain contributions.

    Domain is an exact group label, or None for all records. Missing outcomes
    are excluded from numerator and denominator but not from the sample design.
    Reject singleton design strata; use no finite population correction.
    """
    if not 0 < confidence < 1:
        raise ValueError('Confidence must be in (0,1)')
    rows = list(rows)
    clusters = defaultdict(set)
    active = defaultdict(set)
    selected = []
    ids = set()
    eligible = 0
    for r in rows:
        if not all(r[k] for k in ('id','stratum','psu','group')) or r['id'] in ids:
            raise ValueError('Blank design/group ID or duplicate record ID')
        ids.add(r['id'])
        w, y = r['weight'], r['outcome']
        if not math.isfinite(w) or w <= 0:
            raise ValueError('Weights must be finite and strictly positive')
        if y is not None and (not math.isfinite(y) or (binary and y not in (0,1))):
            raise ValueError('Invalid outcome for selected estimator')
        h, j = r['stratum'], r['psu']
        clusters[h].add(j)
        if domain is None or r['group'] == domain:
            eligible += 1
            if y is not None:
                selected.append(r)
                active[h].add(j)
    if not clusters or any(len(v)<2 for v in clusters.values()):
        raise ValueError('Empty design or singleton stratum: no implicit adjustment')
    if not selected:
        raise ValueError('No nonmissing domain outcomes')
    # Normalize by the maximum selected weight to avoid unnecessary overflow.
    scale = max(r['weight'] for r in selected)
    total = math.fsum(r['weight']/scale for r in selected)
    mean = math.fsum((r['weight']/scale)*r['outcome'] for r in selected)/total
    scores = {h:{j:0. for j in psus} for h, psus in clusters.items()}
    for r in selected:
        scores[r['stratum']][r['psu']] += (r['weight']/scale)/total*(r['outcome']-mean)
    variance = 0.
    for h, psus in scores.items():
        m = len(psus)
        center = math.fsum(psus.values())/m
        variance += m/(m-1)*math.fsum((v-center)**2 for v in psus.values())
    se = math.sqrt(variance)
    df = sum(len(v)-1 for v in active.values())
    critical = float(t.ppf((1+confidence)/2, df)) if df>0 else None
    lo, hi = (mean-critical*se, mean+critical*se) if critical is not None else (None,None)
    warnings = []
    if df < 2: warnings.append('Very few domain degrees of freedom; inference unreliable')
    if se == 0: warnings.append('Zero estimated variance; Wald interval may be unreliable')
    if binary and lo is not None and (lo<0 or hi>1): warnings.append('Wald interval extends beyond [0,1]; not truncated')
    return dict(domain='All' if domain is None else domain, n_eligible=eligible,
        n_valid=len(selected), n_missing=eligible-len(selected),
        estimate=mean, se=se, ci_low=lo, ci_high=hi, confidence=confidence,
        df=df, design_df=sum(len(v)-1 for v in clusters.values()),
        design_strata=len(clusters), design_psus=sum(map(len,clusters.values())),
        active_strata=len(active), active_psus=sum(map(len,active.values())), warnings=warnings)

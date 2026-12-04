"""Export weighted estimates and a static demonstration report."""
import argparse
import csv
import html
import json
from pathlib import Path
from survey import read_rows, estimate

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('csv');p.add_argument('--out',default='reports');p.add_argument('--mean',action='store_true',help='Continuous outcome instead of binary proportion');a=p.parse_args()
    rows=read_rows(a.csv)
    if any(r['group']=='All' for r in rows):
        p.error("Group label All is reserved for the overall estimate")
    results=[estimate(rows,d,binary=not a.mean) for d in [None]+sorted({r['group'] for r in rows})]
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    (out/'estimates.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    with (out/'estimates.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    def fmt(v):return '—' if v is None else f'{v:.4f}'
    cells=''.join('<tr><th>'+html.escape(r['domain'])+'</th>'+''.join(f'<td>{v}</td>' for v in [r['n_valid'],r['n_missing'],fmt(r['estimate']),fmt(r['se']),fmt(r['ci_low'])+' to '+fmt(r['ci_high']),r['df']])+'</tr>' for r in results)
    warnings=''.join('<li>'+html.escape(r['domain']+': '+w)+'</li>' for r in results for w in r['warnings']) or '<li>None triggered by the implemented checks; not proof of validity.</li>'
    (out/'index.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Survey-weighted analysis</title><style>body{{font:16px system-ui;color:#17344b;background:#f5f7fa;margin:0}}main{{max-width:1000px;margin:auto;padding:32px 20px}}section{{background:white;border:1px solid #d9e1e7;border-radius:12px;padding:20px;margin:20px 0}}h1{{font-size:clamp(26px,4vw,38px)}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;border-bottom:1px solid #d9e1e7;padding:12px}}.scroll{{overflow:auto}}small{{color:#456}}.pill{{color:#17675d;font-weight:bold}}</style><main><small>REPRODUCIBLE STATISTICAL METHODS · PROJECT 04</small><h1>Survey-weighted analysis</h1><p>Design-based ratio estimates with stratification and first-stage clustering.</p><section><span class="pill">Design summary</span><p>{results[0]['design_strata']} strata · {results[0]['design_psus']} PSUs · {results[0]['design_df']} design degrees of freedom · {results[0]['n_eligible']} records</p></section><section><h2>Weighted {'means' if a.mean else 'proportions'}</h2><div class="scroll"><table><thead><tr><th>Domain</th><th>Valid n</th><th>Missing n</th><th>Estimate</th><th>SE</th><th>95% CI</th><th>df</th></tr></thead><tbody>{cells}</tbody></table></div><p>Proportions use 0–1 scale. Untruncated t-Wald intervals, domain-specific degrees of freedom. All sample PSUs retained for variance.</p></section><section><h2>Diagnostic warnings</h2><ul>{warnings}</ul><p>The bundled example uses fictional data. Do not publish reports containing sensitive real survey results without appropriate review.</p><p>With-replacement first-stage approximation; no FPC, replicate weights or regression. Missingness is not imputed or corrected.</p></section></main></html>''',encoding='utf-8')
    print(json.dumps(results,indent=2))
if __name__=='__main__':main()

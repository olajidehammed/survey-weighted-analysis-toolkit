"""Generate fictional stratified clustered survey records (not a population model)."""
import csv
import random
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def generate():
    rng=random.Random(20261205)
    for h in range(1,7):
        for j in range(1,5):
            cluster_effect=rng.uniform(-.11,.11)
            for i in range(1,41):
                group=rng.choice(['Urban','Rural'])
                weight=round(rng.uniform(.7,2.5)*(1.3 if group=='Rural' else 1),4)
                probability=.23+.09*(group=='Urban')+cluster_effect+.01*h
                outcome=int(rng.random()<probability)
                if rng.random()<.06: outcome=None
                yield dict(id=f'{h}-{j}-{i}',stratum=str(h),psu=str(j),weight=weight,group=group,outcome=outcome)

if __name__=='__main__':
    p=ROOT/'data/demo.csv'; p.parent.mkdir(exist_ok=True)
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['id','stratum','psu','weight','group','outcome']);w.writeheader();w.writerows(generate())

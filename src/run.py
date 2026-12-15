import os
os.environ["OMP_NUM_THREADS"]="1"
import argparse,json,random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from src.partitioning.prepare import prepare
from src.centralized import baselines
from src.federated import simulation
from src.evaluation.metrics import Recorder

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,default=Path('configs/default.json'))
    parser.add_argument('--smoke',action='store_true')
    parser.add_argument('--methods',nargs='+',default=['mlp','xgb','fedavg','cyclic'],choices=['mlp','xgb','fedavg','cyclic'])
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text())
    if args.smoke:cfg.update(rounds=2,epochs=1,seeds=cfg['seeds'][:1])
    root=args.out or Path('results/smoke' if args.smoke else 'results/main')
    root.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    rows=[]
    for seed in cfg['seeds']:
        for mode in (['iid'] if args.smoke else ['iid','skew']):
            folder=prepare(cfg,seed,mode)
            manifest=json.loads((folder/'manifest.json').read_text())
            train=manifest['shards']['central']
            c=dict(cfg,seed=seed,weight=(train['n']-train['positive'])/train['positive'])
            for method in args.methods:
                central=method in ['mlp','xgb']
                if central and mode!='iid':continue
                random.seed(seed)
                np.random.seed(seed)
                torch.manual_seed(seed)
                name=method+'-'+('pooled' if central else mode)
                out=root/str(seed)/name
                rec=Recorder(folder,out,c)
                (out/'config.json').write_text(json.dumps(dict(c,method=method,mode=mode,features=manifest['features']),indent=2))
                (baselines if central else simulation).run(folder,rec,c,method in ['xgb','cyclic'])
                pd.DataFrame(rec.rows).to_csv(out/'rounds.csv',index=False)
                row=dict(seed=seed,name=name,**rec.rows[-1])
                print(row,flush=True)
                rows.append(row)
    pd.DataFrame(rows).to_csv(root/'comparison.csv',index=False)

if __name__=='__main__':main()

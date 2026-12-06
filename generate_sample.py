"""Create a deterministic synthetic dataset with intentional data errors."""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
n = 450
categories = np.array(['Software', 'Hardware', 'Consulting', 'Support'])
regions = np.array(['North', 'South', 'East', 'West'])
cat = rng.choice(categories, n, p=[.38,.22,.21,.19])
unit = np.where(cat=='Software', 89., np.where(cat=='Hardware', 135., np.where(cat=='Consulting', 210., 55.)))
unit = np.round(unit*rng.uniform(.72, 1.28, n),2)
qty = rng.integers(1, 7, n)
dates = pd.Timestamp('2026-01-01') + pd.to_timedelta(rng.integers(0,300,n),unit='D')
status = rng.choice(['completed', 'pending','cancelled','refunded'],n,p=[.76,.12,.08,.04])
df = pd.DataFrame({'order_id':[f'ORD-{i:05d}' for i in range(1,n+1)],'order_date':dates.strftime('%Y-%m-%d'),'customer':[f'Client-{i:03d}' for i in rng.integers(1,105,n)],'region':rng.choice(regions,n),'category':cat,'quantity':qty.astype(str),'unit_price':[f'{x:.2f}' for x in unit],'total_amount':[f'{x:.2f}' for x in qty*unit],'status':status})
# Deliberate defects, all independent, clearly labelled as synthetic.
df.loc[[21,87,199,342], 'order_id']=df.loc[20, 'order_id']
df.loc[[15,96,124,201,313], 'customer']=''
df.loc[[34,155,278], 'order_date']='2026-99-42'
df.loc[[47,244], 'status']='unknown'
df.loc[[62,171,399], 'quantity']='invalid'
df.loc[[79,298,407], 'total_amount']='-12.00'
df.loc[[84,186,355,414], 'total_amount']='999.00'
df.loc[[118,205], 'region']=''
df.loc[389, 'quantity']='0'
df.loc[409, 'unit_price']='-4.00'
df.loc[422, 'total_amount']='40000.00'
out=Path(__file__).parent/'data'/'sample_orders.csv'
out.parent.mkdir(parents=True,exist_ok=True)
df.to_csv(out,index=False)
print(f'Generated {len(df)} synthetic rows at {out}')

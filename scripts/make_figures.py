"""Render standalone figures from the measured artifacts, without upstream text."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'website/figures'
OUT.mkdir(exist_ok=True)
s=json.loads((ROOT/'results/summary.json').read_text())
p=s['primary']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#293431','text.color':'#293431','axes.edgecolor':'#b1bab1','xtick.color':'#56625b','ytick.color':'#56625b','savefig.facecolor':'white'})
fig,ax=plt.subplots(figsize=(8,3.8),layout='constrained')
x=100*p['retention_advantage'];lo=100*p['lower_95'];hi=100*p['upper_95']
ax.axvline(0,color='#56625b',linestyle='--',linewidth=1)
ax.errorbar([x],[0],xerr=[[x-lo],[hi-x]],fmt='o',color='#82620a',capsize=7,markersize=9,linewidth=3)
ax.axvline(3,color='#b1bab1',linestyle=':',linewidth=1)
ax.text(3,.32,'Frozen +3 pp target',ha='center',fontsize=10,color='#56625b')
ax.set(yticks=[],ylim=(-.8,.8),xlim=(-.8,3.5),xlabel='Selector minus the stronger fixed control (percentage points)',title='The selector did not improve retained content')
ax.text(x,-.32,f'{x:.3f} pp; 95% paired interval [{lo:.3f}, {hi:.3f}]',ha='left',fontsize=10)
fig.savefig(OUT/'primary-comparison.svg',metadata={'Date':None});plt.close(fig)
fig,ax=plt.subplots(figsize=(8,4.8),layout='constrained')
metrics=s['grid'][3]['metrics'];names={'selector':'Selector','source_raw':'Fixed raw','source_rank':'Fixed rank','pooled_raw':'Pooled raw','envelope':'Envelope','all':'Keep all','heuristic':'Heuristic >4.5'}
for i,(k,label) in enumerate(names.items()):
 m=metrics[k];x=m['macro_retention']*100;y=m['macro_failure']*100
 ax.scatter(x,y,s=70 if k=='selector' else 40,color='#82620a' if k=='selector' else '#56625b')
 offsets={'selector':(-48,11),'source_raw':(5,-15),'source_rank':(8,-12),'pooled_raw':(-60,12)}
 ax.annotate(label,(x,y),xytext=offsets.get(k,(8,8)),textcoords='offset points',fontsize=10)
ax.axhline(20,color='#82620a',linestyle='--',linewidth=1)
ax.set(xlim=(0,105),ylim=(0,55),xlabel='Mean per-example claim fraction retained (%)',ylabel='Outputs retaining an unsupported claim (%)',title='Fixed 75-example test split · nominal target 20%')
ax.grid(color='#d7ded3',linewidth=.6);ax.set_axisbelow(True)
fig.savefig(OUT/'retention-failure.svg',metadata={'Date':None});plt.close(fig)
print('Saved 2 standalone SVG figures')

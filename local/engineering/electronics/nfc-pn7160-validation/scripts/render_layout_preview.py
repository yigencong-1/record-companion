"""Render the saved API coordinates; this is not an EDA screenshot or RF simulation."""
from pathlib import Path
import argparse,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Ellipse
from matplotlib.transforms import Affine2D
from matplotlib import font_manager

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=root/'evidence'/'pcb-draft-preview.png')
args=parser.parse_args()
font=font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams['axes.unicode_minus']=False
core=json.loads((root/'evidence'/'eda-readback.json').read_text(encoding='utf-8'))['pcbs'][0]

def rows(filename):
    result=[]
    for line in (root/'eda'/filename).read_text(encoding='utf-8').splitlines():
        if line.startswith('{'):
            a=line.split('||')
            result.append((json.loads(a[0]),json.loads(a[1].rstrip('|'))))
    return result

def plot_poly(ax,p):
    # These drafts contain only straight segments. Reject a curve instead of drawing it incorrectly.
    assert all(not isinstance(v,str) or v=='L' for v in p['path'])
    path=[v for v in p['path'] if isinstance(v,(int,float))]
    points=list(zip(path[::2],path[1::2]));layer=p['layerId']
    color={1:'#bd3838',2:'#275da7',11:'#253c50'}[layer]
    ax.plot([x*.0254 for x,y in points],[y*.0254 for x,y in points],color=color,linewidth=max(.7,p['width']*.0254*2) if layer!=11 else 1.5)

fig,axs=plt.subplots(1,2,figsize=(12,5.5),dpi=180)
for ax in axs:
    ax.set_aspect('equal');ax.set_xlabel('mm');ax.set_ylabel('mm');ax.grid(alpha=.12)
ax=axs[0]
for h,p in rows('core-native.epcb'):
    if h['type']=='POLY' and p['layerId']==11:plot_poly(ax,p)
for c in core['components']:
    xs=[];ys=[]
    for pad in c['pads']:
        x,y=pad['x']*.0254,pad['y']*.0254;shape=pad['shape'];xs.append(x);ys.append(y)
        if shape[0] in ['RECT','OVAL','ELLIPSE']:
            w,h=shape[1]*.0254,shape[2]*.0254
            patch=Rectangle((x-w/2,y-h/2),w,h,color='#ba4141',alpha=.65) if shape[0]=='RECT' else Ellipse((x,y),w,h,color='#ba4141',alpha=.65)
            if len(shape)>3 and isinstance(shape[3],(int,float)):
                patch.set_transform(Affine2D().rotate_deg_around(x,y,shape[3])+ax.transData)
            ax.add_patch(patch)
    if xs:ax.text(sum(xs)/len(xs),max(ys)+.6,c['ref'],ha='center',fontsize=5.5,color='#164e79')
ax.set_xlim(-1,46);ax.set_ylim(-1,34)
ax.set_title('核心板：4层 / 36器件 / 未布线',fontproperties=font,fontsize=12)

ax=axs[1]
for h,p in rows('antenna-native.epcb'):
    if h['type']=='POLY':plot_poly(ax,p)
    elif h['type']=='PAD':
        x,y=p['centerX']*.0254,p['centerY']*.0254
        ax.add_patch(Ellipse((x,y),p['defaultPad']['width']*.0254,p['defaultPad']['height']*.0254,color='#bf8e27'))
        ax.text(x,y-1.5,p['num'],ha='center',fontsize=8)
    elif h['type']=='VIA':
        ax.add_patch(Ellipse((p['centerX']*.0254,p['centerY']*.0254),.65,.65,color='#806a9a'))
ax.set_xlim(-1,45);ax.set_ylim(-1,46)
ax.set_title('天线板：2层 / 外铜40×40 mm / 4匝',fontproperties=font,fontsize=12)
fig.text(.5,.035,'由嘉立创导出坐标绘制的辅助预览；核心未布线；天线尚未测阻抗或匹配',ha='center',fontproperties=font,fontsize=10,color='#475569')
fig.tight_layout(rect=(0,.08,1,1))
args.output.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(args.output);plt.close(fig)
print('Saved source-derived PCB preview:',args.output)

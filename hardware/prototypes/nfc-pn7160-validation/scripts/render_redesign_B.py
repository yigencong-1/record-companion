"""Plot actual EDA readback; no RF simulation or fabricated screenshot."""
import argparse, json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse
from matplotlib import font_manager

base=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('readback',type=Path,nargs='?',default=base/'evidence/B-eda-readback.json');p.add_argument('output',type=Path,nargs='?',default=base/'evidence/B-pcb-routed-preview.png');a=p.parse_args()
d=json.loads(a.readback.read_text(encoding='utf-8'));d=d.get('value',d)
font=font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams['font.family']=font.get_name();plt.rcParams['axes.unicode_minus']=False
fig,axs=plt.subplots(1,3,figsize=(16,6),dpi=170)
colors={1:'#d33c42',2:'#236ac0',16:'#a467ce',11:'#243c4a'}

def native_rows(source):
    for line in source.splitlines():
        if '||' not in line:continue
        h,body=line.split('||',1)
        try:yield json.loads(h),json.loads(body.rstrip('|'))
        except json.JSONDecodeError:continue

def poly(ax,b):
    path=b.get('path',[])
    if not path or any(isinstance(v,str) and v!='L' for v in path):return
    pts=[v for v in path if isinstance(v,(int,float))]
    xy=list(zip(pts[::2],pts[1::2]))
    ax.plot([x*.0254 for x,y in xy],[y*.0254 for x,y in xy],color=colors.get(b.get('layerId'),'#7b8290'),lw=max(.7,b.get('width',1)*.0254*3),zorder=2)

core,ant=d['pcbs']
for ax in axs:
    ax.set_aspect('equal');ax.grid(alpha=.10);ax.set_xlabel('mm');ax.set_ylabel('mm')
for ax,selected in [(axs[0],[1]),(axs[1],[2,16])]:
    for h,b in native_rows(core['source']):
        if h.get('type')=='POLY' and b.get('layerId')==11:poly(ax,b)
    for l in core['lines']:
        if l['layer'] in selected:ax.plot([l['startX']*.0254,l['endX']*.0254],[l['startY']*.0254,l['endY']*.0254],color=colors[l['layer']],lw=max(.65,l['width']*.0254*3),zorder=3)
    for c in core['components']:
        for pad in c['pads']:
            x,y=pad['x']*.0254,pad['y']*.0254;s=pad['shape'];w,h=s[1]*.0254,s[2]*.0254
            n=int(pad['number']) if str(pad['number']).isdigit() else 0
            rotate=abs(c['rotation'])%180==90 or (c['ref']=='U1' and (11<=n<=20 or 31<=n<=40))
            if rotate:w,h=h,w
            color='#d5a947' if c['ref'].startswith('J') else '#c84649'
            alpha=.8 if selected==[1] or c['ref'].startswith('J') else .15
            patch=Rectangle((x-w/2,y-h/2),w,h,facecolor=color,alpha=alpha) if s[0]=='RECT' else Ellipse((x,y),w,h,facecolor=color,alpha=alpha)
            ax.add_patch(patch)
        if selected==[1]:ax.text(c['x']*.0254,c['y']*.0254+.65,c['ref'],ha='center',va='bottom',fontsize=6.2,color='#253c50',zorder=6)
    for v in core['vias']:
        x,y=v['x']*.0254,v['y']*.0254
        ax.add_patch(Ellipse((x,y),v['diameter']*.0254,v['diameter']*.0254,facecolor='#6e9467',edgecolor='#476443',lw=.3,zorder=4))
        ax.add_patch(Ellipse((x,y),v['holeDiameter']*.0254,v['holeDiameter']*.0254,facecolor='white',zorder=5))
    ax.set_xlim(-1,46);ax.set_ylim(-1,33)
axs[0].set_title('B版核心板｜顶层实际走线')
axs[1].set_title('核心板｜L3紫色／底层蓝色\nL2为连续接地铜，独立检查内孔')
for h,b in native_rows(ant['source']):
    typ=h.get('type')
    if typ=='POLY':poly(axs[2],b)
    elif typ=='PAD':
        x,y=b['centerX']*.0254,b['centerY']*.0254
        axs[2].add_patch(Ellipse((x,y),b['defaultPad']['width']*.0254,b['defaultPad']['height']*.0254,facecolor='#d5a947'))
    elif typ=='VIA':
        axs[2].add_patch(Ellipse((b['centerX']*.0254,b['centerY']*.0254),.65,.65,facecolor='#6e9467'))
axs[2].set_xlim(-1,45);axs[2].set_ylim(-1,45);axs[2].set_title('分离天线板｜2层、板框44×44mm、4匝')
core_errors=sum(x.get('count',0) for x in core['drc'])
fig.suptitle(f'PN7160 验证B｜4层核心＋2层分离天线｜核心严格DRC {core_errors}项',fontsize=16)
fig.text(.5,.035,'根据官方EDA读回绘制的辅助预览；原生工程为审阅依据。天线、匹配与读卡性能尚未实测。',ha='center',fontsize=10,color='#465569')
fig.tight_layout(rect=(0,.075,1,.94));a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output);plt.close(fig)
print(a.output)

import numpy as np, re,io,subprocess,concurrent.futures
p=np.array([[-830,21],[-801,-38],[-777,18],[-749,-26],[-725,25],[-695,-51],[-664,21],[-643,-23],[-620,17],[-594,-40],[-566,26],[-541,-29],[-516,20],[-493,-49],[-466,23],[-442,-41],[-414,19],[-390,-20],[-364,23],[-332,-55],[-300,25],[-277,-18],[-253,14],[-218,-44],[-190,24],[-165,-20],[-141,16],[-108,-54],[-77,23],[-55,-32],[-32,24],[-8,-41],[15,22],[33,-18],[53,0],[72,-16],[86,19],[104,-30],[126,30],[158,-68],[205,0],[400,0]])
def signal(y):
 i=np.searchsorted(p[:,0],y)-1
 a,b=p[i].T;c,d=p[i+1].T
 return b+(d-b)*(.5-.5*np.cos(np.pi*(y-a)/(c-a)))
def ease(v):
 v=np.clip(v,0,1)
 return v*v*(3-2*v)
def path(t):
 h=760*(0.58*(1-t)**3+0.42*(1-(8*t-t**8)/7))
 y=np.arange(0,316.1,.25)
 e=np.minimum(y,316-y)
 w=ease((e-52)/20)
 q=y-h
 x=324+w*signal(q)+(ease((e-21)/51)-w)*np.where(y>=53,signal(y),0)
 Y=np.arange(0,317,2)
 a=np.arange(-32,33)
 z=x[np.clip(Y[:,None]*4+a,0,len(x)-1)]
 r=np.sqrt(64-(a/4)**2)
 def seam(v,side):
  v=np.convolve(np.pad(v,(2,2),mode='edge'),[.04,.18,.56,.18,.04],'valid')[26:133].round(1)
  if side==1:v=v[::-1]
  v[0]=v[-1]=324+8*side
  edges.append(v)
  # Shape-preserving cubic Hermite tangents, vertical at the arc joins
  slopes=np.diff(v)
  m=np.zeros(len(v))
  for j,(a,b) in enumerate(zip(slopes,slopes[1:]),1):
   if a*b>0:m[j]=2*a*b/(a+b)
  step=-side*2
  ys=(52 if side==-1 else 264)+step*np.arange(len(v))
  return 'C'+' '.join(f'{v[j]+m[j]/3:.2f} {ys[j]+step/3:.3f} {v[j+1]-m[j+1]/3:.2f} {ys[j]+2*step/3:.3f} {v[j+1]:.1f} {ys[j+1]}' for j in range(len(slopes)))
 edges=[]
 left=seam((z-r).min(1),-1)
 right=seam((z+r).max(1),1)
 assert min(edges[1][::-1]-edges[0])>15.8
 assert min(edges[0])>226 and max(edges[1])<401
 return ('M52 0H264A52 52 0 0 1 316 52'+left+
 'A52 52 0 0 1 264 316H52A52 52 0 0 1 0 264V52A52 52 0 0 1 52 0Z '
 'M103 64H194a32 32 0 0 1 0 64H103Z M103 188H194a32 32 0 0 1 0 64H103Z '
 'M384 0H596A52 52 0 0 1 648 52V115H562a86 86 0 1 0 7 72H470q-7 0-7-7v-42q0-7 7-7H648V264A52 52 0 0 1 596 316H384A52 52 0 0 1 332 264'+right+'A52 52 0 0 1 384 0Z')
from pathlib import Path
out=Path(__file__).resolve().parent/'assets'
out.mkdir(exist_ok=True)
paths=[path(i/75) for i in range(76)]
assert all(d.count('A52 52 0 0 1 ')==8 for d in paths)
head='<svg xmlns="http://www.w3.org/2000/svg" fill="#061b33" viewBox="0 0 648 316"><title>Billinge Group</title>'
def still(d):return head+'<path fill-rule="evenodd" d="'+d+'"/></svg>'
static=still(paths[-1])
(out/'BG.svg').write_text(static)
(out/'BG-white.svg').write_text(static.replace('#061b33','#ffffff'))
(out/'BG-animated.svg').write_text(head+'<style>@media(prefers-reduced-motion:reduce){#run{display:none}#rest{display:inline}}</style><path id="rest" display="none" fill-rule="evenodd" d="'+paths[-1]+'"/><path id="run" fill-rule="evenodd" d="'+paths[-1]+'"><animate attributeName="d" dur="1.5s" fill="freeze" values="'+';'.join(paths)+'"/></path></svg>')
import sys
if '--preview' not in sys.argv:sys.exit()
from PIL import Image
def render(d):
 return Image.open(io.BytesIO(subprocess.check_output(['inkscape','--pipe','--export-type=png','-b','white'],input=still(d).encode(),stderr=subprocess.DEVNULL))).convert('RGB')
with concurrent.futures.ThreadPoolExecutor(6) as pool: frames=list(pool.map(render,paths))
for f in frames:
 for box in [(0,0,648,52),(0,264,648,316),(0,52,230,264),(380,52,648,264)]:
  f.paste(frames[-1].crop(box),box)
frames[0].save(out.parent/'preview.gif',save_all=True,append_images=frames[1:],duration=[20]*75+[100])
a=np.array([np.asarray(f).astype('int16') for f in frames])
diff=np.max(np.abs(a-a[-1]),axis=(0,3))
diff[52:264,230:380]=0
print('outside seam',diff.max(),np.count_nonzero(diff),np.argwhere(diff)[:10])

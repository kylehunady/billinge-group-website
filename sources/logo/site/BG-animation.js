// Derived by tools/derive_logo.mjs from sources/logo/BG-Claude-final/BG-animation.js: seam half-width 11 (package: 9).
// All coordinates use the SVG viewBox 0 0 760 440. No dependencies.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const mod=(x,n)=>((x%n)+n)%n;
const gauss=(x,c,w)=>Math.exp(-(((x-c)/w)**2));
function waveform(u,t=1){
 const q=clamp(t,0,1), e=1-(1-q)**3;
 const z=mod(u-.056635-2.4*(1-e),1);
 const base=15*gauss(z,.27,.064)-40*gauss(z,.44,.076)+25*gauss(z,.60,.065)-17*gauss(z,.74,.055)+5*Math.sin(z*19);
 const extra=19*Math.exp(-((mod(z-.055+.5,1)-.5)**2)/.048**2)-27*gauss(z,.155,.050)+24*gauss(z,.88,.055);
 const edge=clamp(Math.min(u,1-u)/.24,0,1);
 const envelope=edge*edge*(3-2*edge);
 return (1.5-.4*e)*(base+(1-e)*extra)*envelope;
}
function seamPoint(y,t,side){
 const u=(y-65)/300;
 const dist=Math.max(0,Math.min(y-65,365-y));
 const width=11+Math.max(0,55-Math.sqrt(Math.max(0,65**2-Math.max(0,65-dist)**2)));
 const taper=Math.min(1,dist/45);
 return [380+waveform(u,t)*taper+side*width,y];
}
// Cubic interpolation gives a smooth, resolution-independent vector contour.
function smoothPath(points,move=true){
 let d=move?`M${points[0][0]},${points[0][1]}`:`L${points[0][0]},${points[0][1]}`;
 for(let i=0;i<points.length-1;i++){
  const a=points[Math.max(0,i-1)],b=points[i],c=points[i+1],f=points[Math.min(points.length-1,i+2)];
  d+=`C${b[0]+(c[0]-a[0])/6},${b[1]+(c[1]-a[1])/6} ${c[0]-(f[0]-b[0])/6},${c[1]-(f[1]-b[1])/6} ${c[0]},${c[1]}`;
 }
 return d;
}
function seamPath(t=1){
 const n=900, left=[],right=[];
 for(let i=0;i<=n;i++){const y=58+315*i/n;left.push(seamPoint(y,t,-1));right.push(seamPoint(y,t,1));}
 return smoothPath(left)+smoothPath(right.reverse(),false)+'Z';
}
const activeBG = new WeakMap();
function playBG(root=document){
 const seam=root.querySelector('#bg-seam');
 if(!seam)return;
 const old=activeBG.get(seam);if(old)cancelAnimationFrame(old);
 if(!seam.dataset.finalPath)seam.dataset.finalPath=seam.getAttribute('d');
 const finalPath=seam.dataset.finalPath;
 if(matchMedia('(prefers-reduced-motion: reduce)').matches){seam.setAttribute('d',finalPath);return;}
 const start=performance.now();
 function tick(now){
  const t=Math.min((now-start)/1000,1);
  seam.setAttribute('d',t===1?finalPath:seamPath(t));
  if(t<1)activeBG.set(seam,requestAnimationFrame(tick));else activeBG.delete(seam);
 }
 seam.setAttribute('d',seamPath(0));activeBG.set(seam,requestAnimationFrame(tick));
}

// usage: node capture.js <newtab.html> <outprefix>
// Builds a minimal page with the name's CSS taken from the given newtab.html, steps the animations
// deterministically (Web Animations currentTime) through the K's turn and saves crops around the K.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const [html,prefix]=process.argv.slice(2);
const L=fs.readFileSync(html,'utf8').split('\n');
const css=[L.find(l=>l.startsWith('h1{line-height')),...(()=>{const a=L.findIndex(l=>l.startsWith('h1 img{'));return L.slice(a,a+2)})(),
 ...(()=>{const a=L.findIndex(l=>l.startsWith('h1{position:relative'));const b=L.findIndex(l=>l.startsWith('@media (prefers-reduced-motion:reduce){.wm-glow'));return L.slice(a,b+1)})()].join('\n');
const svg='file://'+path.resolve(__dirname,'../../../../ike/resources/wordmark.svg');
const page=`<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;background:#1b1e24;display:flex;justify-content:center;padding-top:40px}${css}</style>
<body class="fx"><h1 id=h><img class="wm-base" src="${svg}"><img class="wm-glow" src="${svg}"><img class="wm-k" src="${svg}"></h1>`;
(async()=>{const b=await chromium.launch();
for(const dpr of [1,2]){const p=await b.newPage({viewport:{width:600,height:140},deviceScaleFactor:dpr});
 const pf=path.join(require('os').tmpdir(),'ktest-'+process.pid+'.html');fs.writeFileSync(pf,page);await p.goto('file://'+pf);await p.waitForTimeout(300);
 await p.evaluate(()=>document.querySelectorAll('h1 img').forEach(i=>i.classList.add('on')));
 const box=await p.evaluate(()=>{const r=document.querySelector('.wm-base').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}});
 // crop: K is 32.7-39.7% of width; take 26%..48% so the t and the o are visible too
 const clip={x:box.x+box.w*.26,y:box.y-6,width:box.w*.22,height:box.h+12};
 for(let t=1440;t<=2060;t+=30){
  await p.evaluate(t=>{document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})},t);
  await p.waitForTimeout(30);
  await p.screenshot({path:`${prefix}-dpr${dpr}-${t}.png`,clip});}
 await p.close();}
await b.close()})();

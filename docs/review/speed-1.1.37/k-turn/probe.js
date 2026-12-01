const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os');
const html=process.argv[2];const L=fs.readFileSync(html,'utf8').split('\n');
const a=L.findIndex(l=>l.startsWith('h1 img{')),c=L.findIndex(l=>l.startsWith('h1{position:relative')),d=L.findIndex(l=>l.startsWith('@media (prefers-reduced-motion:reduce){.wm-glow'));
const css=[L.find(l=>l.startsWith('h1{line-height')),...L.slice(a,a+2),...L.slice(c,d+1)].join('\n');
const svg='file://'+path.resolve('/home/user/IKE-Browser/ike/resources/wordmark.svg');
const page=`<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;background:#1b1e24;display:flex;justify-content:center;padding-top:40px}${css}</style><body class="fx"><h1><img class="wm-base" src="${svg}"><img class="wm-glow" src="${svg}"><img class="wm-k" src="${svg}"></h1>`;
const pf=path.join(os.tmpdir(),'kp.html');fs.writeFileSync(pf,page);
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:600,height:140},deviceScaleFactor:2});await p.goto('file://'+pf);await p.waitForTimeout(300);
await p.evaluate(()=>document.querySelectorAll('h1 img').forEach(i=>i.classList.add('on')));
for(const t of [1770,2040]){for(const hide of ['none','.wm-k','.wm-base','.wm-glow']){
 await p.evaluate(([t,h])=>{document.querySelectorAll('h1 img').forEach(i=>i.style.visibility='');if(h!='none')document.querySelector(h).style.visibility='hidden';document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})},[t,hide]);
 await p.waitForTimeout(30);
 const box=await p.evaluate(()=>{const r=document.querySelector('.wm-base').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}});
 await p.screenshot({path:`/tmp/claude-0/s/p-${t}-${hide.replace('.','')}.png`,clip:{x:box.x+box.w*.30,y:box.y,width:box.w*.14,height:box.h}});}}
await b.close()})();

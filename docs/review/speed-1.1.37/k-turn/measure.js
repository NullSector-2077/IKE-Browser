const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:4000,height:400}});
await p.setContent('<body style="margin:0;background:#000"><img id=i src="file:///home/user/IKE-Browser/ike/resources/wordmark.svg" style="width:4000px;display:block">');
await p.goto('file:///home/user/IKE-Browser/ike/resources/wordmark.svg');
await p.setViewportSize({width:4000,height:400});
await p.evaluate(()=>{document.documentElement.style.width='4000px'});
const svgsize=await p.evaluate(()=>{const s=document.documentElement;s.setAttribute('width','4000');s.setAttribute('height','349');return 1});
const buf=await p.screenshot({omitBackground:true,clip:{x:0,y:0,width:4000,height:349}});
require('fs').writeFileSync('/tmp/claude-0/s/wm.png',buf);await b.close()})();

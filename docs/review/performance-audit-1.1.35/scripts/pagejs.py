SCROLL_START = r"""(function(){window.__aud={done:false};var f=[],last=performance.now(),run=true;
function tick(t){f.push(t-last);last=t;if(run)requestAnimationFrame(tick)}requestAnimationFrame(tick);
var i=0;var iv=setInterval(function(){window.scrollBy(0,(i<15?120:600));i++;if(i>=30){clearInterval(iv);run=false;
f.shift();f.sort(function(a,b){return a-b});var n=f.length,sum=f.reduce(function(a,b){return a+b},0);
window.__aud={done:true,frames:n,fps:n?Math.round(1000*n/sum):0,p50:f[Math.floor(n*.5)]||0,p95:f[Math.floor(n*.95)]||0,
max:f[n-1]||0,janky:f.filter(function(x){return x>34}).length}}},100);return 1})()"""
SCROLL_READ = "JSON.stringify(window.__aud||null)"
INFO = r"""JSON.stringify((function(){var n=performance.getEntriesByType('navigation')[0]||{};var r=performance.getEntriesByType('resource');
return {dcl:Math.round(n.domContentLoadedEventEnd||0),load:Math.round(n.loadEventEnd||0),res:r.length,
bytes:r.reduce(function(a,x){return a+(x.transferSize||0)},0),dom:document.getElementsByTagName('*').length,
frames:document.getElementsByTagName('iframe').length,title:document.title.slice(0,60),url:location.href.slice(0,100)}})())"""

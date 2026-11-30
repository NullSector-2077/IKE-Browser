"""Writes the local test pages of the audit into the current folder (served with python3 -m http.server 8000)."""
import os, random, struct, zlib
random.seed(1)
open("light.html","w").write("<!doctype html><html lang=en><head><meta charset=utf-8><title>Light</title><style>body{font:16px sans-serif;max-width:800px;margin:auto;background:#fff;color:#222}h1{color:#036}</style></head><body><h1>Light page</h1>" + "".join("<p>Paragraph %d. Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. <a href='#p%d'>link</a></p>" % (i,i) for i in range(60)) + "</body></html>")
rows = "".join("<tr><td>%d</td><td style='color:#%06x'>Item %d</td><td><span class=b>%s</span></td><td><button>Buy</button></td></tr>" % (i, random.randint(0,0xffffff), i, "x"*random.randint(3,20)) for i in range(2500))
css = "".join(".c%d{color:#%06x;background:#%06x;border:1px solid #%06x;padding:%dpx}\n" % (i, random.randint(0,0xffffff), random.randint(0xd00000,0xffffff), random.randint(0,0xffffff), i%7) for i in range(5000))
open("heavy-dom.html","w").write("<!doctype html><html><head><meta charset=utf-8><title>DOM heavy</title><style>:root{--bg:#fafafa;--fg:#111;--accent:#0a7}body{background:var(--bg);color:var(--fg);font:14px sans-serif}td{border-bottom:1px solid #ddd;padding:2px 8px}.b{background:var(--accent);color:#fff;border-radius:4px;padding:0 4px}%s</style></head><body><h1>DOM heavy</h1><table>%s</table>%s</body></html>" % (css, rows, "".join("<div class=c%d>block %d</div>" % (i, i) for i in range(0,5000,5))))
def png(w,h,rgb):
    raw=b"".join(b"\0"+bytes(rgb)*w for _ in range(h))
    def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
os.makedirs("img",exist_ok=True)
for i in range(120):
    open("img/i%d.png"%i,"wb").write(png(320,200,(random.randint(0,255),random.randint(0,255),random.randint(0,255))))
open("images.html","w").write("<!doctype html><html><head><meta charset=utf-8><title>Images</title><style>body{background:#fff}img{margin:4px;border-radius:6px;box-shadow:0 2px 6px #0003}</style></head><body><h1>Images</h1>" + "".join("<img src='img/i%d.png' width=320 height=200 alt=''>" % i for i in range(120)) + "</body></html>")
open("frame.html","w").write("<!doctype html><html><head><meta charset=utf-8><style>body{background:#f3f3f3;font:13px sans-serif}</style></head><body><p>frame content <b>bold</b> <a href=#>a</a></p><div style='width:100px;height:40px;background:linear-gradient(#fff,#ccc)'></div></body></html>")
open("iframes.html","w").write("<!doctype html><html><head><meta charset=utf-8><title>Iframes</title></head><body><h1>30 frames</h1>" + "".join("<iframe src='frame.html?%d' width=300 height=120></iframe>" % i for i in range(30)) + "</body></html>")
open("dynamic.html","w").write("""<!doctype html><html><head><meta charset=utf-8><title>Dynamic</title><style>
body{background:#fff;font:14px sans-serif}.box{width:40px;height:40px;background:#39f;display:inline-block;margin:3px;animation:spin 2s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}#log div{border-bottom:1px solid #eee}</style></head><body><h1>Dynamic</h1>
<canvas id=c width=600 height=300></canvas><div>""" + "<span class=box></span>"*40 + """</div><div id=log></div><script>
const c=document.getElementById('c').getContext('2d');let t=0;
function draw(){t++;c.fillStyle='#fff';c.fillRect(0,0,600,300);for(let i=0;i<50;i++){c.fillStyle='hsl('+((i*7+t)%360)+',80%,50%)';c.fillRect((i*37+t)%600,(i*23)%300,20,20)}requestAnimationFrame(draw)}draw();
const log=document.getElementById('log');let n=0;setInterval(()=>{const d=document.createElement('div');d.textContent='entry '+(n++);d.style.color='#'+(n*1234567%16777215).toString(16).padStart(6,'0');log.prepend(d);if(log.children.length>200)log.lastChild.remove()},100);
</script></body></html>""")
open("bigcss.html","w").write("<!doctype html><html><head><meta charset=utf-8><title>Big CSS</title><style>%s</style></head><body>%s</body></html>" % ("".join(".k%d .x%d > a:hover, .k%d::before{color:rgb(%d,%d,%d);background-color:#%06x;box-shadow:0 0 3px #%06x;border-color:hsl(%d,50%%,60%%)}\n" % (i,i,i,random.randint(0,255),random.randint(0,255),random.randint(0,255),random.randint(0,0xffffff),random.randint(0,0xffffff),i%360) for i in range(20000)), "".join("<div class='k%d'><span class='x%d'><a href=#>t%d</a></span></div>" % (i,i,i) for i in range(0,20000,10))))
open("requests.html","w").write("<!doctype html><html><head><meta charset=utf-8><title>Requests</title></head><body>" + "".join("<img src='img/i%d.png?r=%d' width=16 height=10>" % (i%120, i) for i in range(400)) + "</body></html>")

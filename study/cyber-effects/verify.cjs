const assert = require("node:assert/strict");
const {createServer} = require("node:http");
const {readFile} = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require("playwright");
const {catalog} = require("./effects.js");

(async () => {
  const resources = ["ike.svg","wordmark.svg","fonts/orbitron.ttf","newtab-background.webp"];
  const files = new Set([
    ...["index.html","effects.js","gallery.js","qr-demo.png"].map(f=>"/study/cyber-effects/"+f),
    ...resources.map(f=>"/ike/resources/"+f)
  ]);
  const types = {html:"text/html",js:"text/javascript",svg:"image/svg+xml",webp:"image/webp",png:"image/png",ttf:"font/ttf"};
  const server = createServer(async (req,res)=>{
    if (req.url === "/offline.html" && process.env.IKE_STUDY_OFFLINE) {
      const file = await readFile(process.env.IKE_STUDY_OFFLINE);
      res.writeHead(200,{"Content-Type":"text/html"}).end(file);
      return;
    }
    if (!files.has(req.url)) { res.writeHead(404).end(); return; }
    try {
      const file = await readFile(path.join(__dirname,"../..",req.url));
      res.writeHead(200,{"Content-Type":types[req.url.split(".").pop()]}).end(file);
    } catch {res.writeHead(500).end();}
  });
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const origin = "http://127.0.0.1:"+server.address().port;
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium"});
    const page = await browser.newPage({viewport:{width:1366,height:850}});
    const errors = [];
    const remote = [];
    page.on("pageerror",error=>errors.push(String(error)));
    page.on("requestfailed",request=>errors.push(request.url()));
    page.on("request",request=>{if (/^https?:/.test(request.url()) && !request.url().startsWith(origin+"/")) remote.push(request.url());});
    await page.goto(origin+"/study/cyber-effects/index.html");
    assert.equal(await page.locator("article").count(),14);
    await page.evaluate(()=>document.fonts.ready);
    if (process.env.IKE_STUDY_SCREENSHOT) await page.screenshot({path:process.env.IKE_STUDY_SCREENSHOT,fullPage:true});
    for (const [id,,ms] of catalog) {
      const card = page.locator("#CE-"+id);
      await card.scrollIntoViewIfNeeded();
      const svg = card.locator(".drawing");
      const still = await svg.innerHTML();
      await card.getByRole("button",{name:"Riproduci"}).click();
      await page.waitForFunction(([id,still])=>document.querySelector("#CE-"+id+" .drawing").innerHTML!==still,[id,still]);
      await page.waitForFunction((id)=>!stages.get(document.getElementById("CE-"+id)).running(),id,{timeout:ms+1500});
      await card.getByRole("button",{name:"Fotogramma"}).click();
      assert.equal(await svg.innerHTML(),still);
    }
    await page.locator("#CE-A select").selectOption("2");
    assert.equal(await page.locator("#CE-A .output").textContent(),"Fallita");
    await page.locator("#CE-C select").last().selectOption("1");
    assert.equal(await page.locator("#CE-C select").last().inputValue(),"1");
    await page.locator("#CE-L select").selectOption("1");
    assert.equal(await page.locator("#CE-L svg path").count(),1);
    await page.locator("#theme").selectOption("light");
    assert.equal(await page.locator("body").getAttribute("class"),"light");
    if (process.env.IKE_STUDY_LIGHT_SCREENSHOT) {
      await page.screenshot({path:process.env.IKE_STUDY_LIGHT_SCREENSHOT,fullPage:true});
    }
    await page.locator("#CE-H .play").click();
    await page.evaluate(()=>window.scrollTo(0,0));
    await page.waitForFunction(()=>!stages.get(document.getElementById("CE-H")).running());
    await page.locator("#CE-J").scrollIntoViewIfNeeded();
    await page.evaluate(()=>{
      const button = document.querySelector("#CE-J .play");
      for (let i=0;i<150;i++) button.click();
    });
    await page.waitForFunction(()=>!stages.get(document.getElementById("CE-J")).running());
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.locator("#CE-H .play").click();
    assert.equal(await page.evaluate(()=>stages.get(document.getElementById("CE-H")).running()),false);
    assert.equal(await page.locator("#CE-G img[alt^=QR]").evaluate(img=>img.naturalWidth>0),true);
    for (const width of [390,3840]) {
      await page.setViewportSize({width,height:width===3840?2160:844});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    }
    if (process.env.IKE_STUDY_OFFLINE) {
      const offline = await browser.newPage();
      const fetches = [];
      offline.on("request",r=>{if (/^https?:/.test(r.url())) fetches.push(r.url());});
      await offline.goto(origin+"/offline.html");
      assert.equal(await offline.locator("article").count(),14);
      assert.equal(await offline.locator("#CE-G img[alt^=QR]").evaluate(img=>img.naturalWidth>0),true);
      await offline.evaluate(()=>document.fonts.ready);
      assert.deepEqual(fetches,[origin+"/offline.html"]);
      await offline.close();
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(remote,[]);
    console.log("14/14 riproduzioni, fotogrammi, selettori; scroll, 150 riavvii, movimento ridotto, QR, layout 390–3840 px; 0 richieste HTTP esterne.");
  } finally {await browser?.close(); server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

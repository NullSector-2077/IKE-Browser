// Runs the NPL probe in Brave (reference browser), two loads per session, two sessions. Study material.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const out = { sessions: [] };
  for (let s = 0; s < 2; s++) {
    const dir = fs.mkdtempSync('/tmp/brave-prof-');
    const ctx = await chromium.launchPersistentContext(dir, {
      executablePath: process.argv[2], headless: false,
      args: ['--no-sandbox', '--ignore-gpu-blocklist', '--lang=en-US'], viewport: { width: 1280, height: 800 },
    });
    const page = ctx.pages()[0] || await ctx.newPage();
    const loads = [];
    for (let i = 0; i < 2; i++) {
      await page.goto('http://127.0.0.1:8765/probe.html');
      loads.push(await page.evaluate(() => window.__run()));
    }
    out.sessions.push(loads);
    await ctx.close();
  }
  fs.writeFileSync(process.argv[3], JSON.stringify({ loads: out.sessions.flat() }, null, 1));
})();

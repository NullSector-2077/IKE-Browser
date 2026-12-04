/* Generate the bounded vector frames used by the experimental Qt renderer. */
const {catalog, svg} = require("./effects.js");
const {writeFileSync} = require("node:fs");
const {gzipSync} = require("node:zlib");
const path = require("node:path");
const extra = [
  ["O","Workspace Coupler",220,"M20 60h65l18-14h26m171 14h-65l-18 14h-26"],
  ["P","Split Link",220,"M20 38h117l23 22m140 22H183l-23-22"],
  ["Q","Find Lock",180,"M30 46h70l18 14h27m145 14h-70l-18-14h-27"],
  ["R","Circuit Rest",600,"M35 83h65l22-22h77l22-22h64"]
];
const frames = {};
for (const [id,name,ms,,,states] of catalog) {
  frames[id] = [name,ms,states.split("|").map((_, state)=>{
    const count=Math.ceil(ms*(id==="H"?18:30)/1000)+1;
    return Array.from({length:count}, (_,i)=>svg(id,i/(count-1),state));
  })];
}
for (const [id,name,ms,d] of extra) {
  const count=Math.ceil(ms*30/1000)+1;
  frames[id] = [name,ms,[Array.from({length:count},(_,i)=>{
    const t=i/(count-1);
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 120" fill="none" stroke="#65c2ef" stroke-width="4"><path d="${d}" opacity="${Math.sin(Math.PI*t)}" pathLength="100" stroke-dasharray="26 74" stroke-dashoffset="${-100*t}"/></svg>`;
  })]];
}
const manifest = {};
let offset = 0;
const chunks = Object.entries(frames).map(([id,[name,ms,variants]])=>{
  const data = gzipSync(JSON.stringify(variants), {level:9});
  manifest[id] = [name,ms,offset,data.length];
  offset += data.length;
  return data;
});
const index = Buffer.from(JSON.stringify(manifest));
const size = Buffer.alloc(4);
size.writeUInt32BE(index.length);
const dest = path.resolve(__dirname,"../../ike/resources/cyber-trial.dat");
writeFileSync(dest,Buffer.concat([size,index,...chunks]));

const gallery = document.querySelector("#gallery");
const assets = "../../ike/resources/";
const media = matchMedia("(prefers-reduced-motion: reduce)");
const stages = new Map();
const jump = document.querySelector("#jump");
const theme = document.querySelector("#theme");
const contexts = {
  D: `<img alt="" src="${assets}ike.svg">`,
  G: '<img alt="QR di esempio per https://example.org/" src="qr-demo.png">',
  H: `<div class="home"><img alt="" src="${assets}ike.svg"><img alt="I.K.E." src="${assets}wordmark.svg"></div>`,
  I: '<div class="progress"><i></i></div>',
  J: '<span class="switch"><i></i></span>',
  K: '<div class="tab">◉ Documentazione</div>',
  N: '<div class="chart"><div>Script<i style="--length:44%"></i><strong>124</strong></div><div>Cookie<i style="--length:29%"></i><strong>82</strong></div><div>Rete<i style="--length:11%"></i><strong>31</strong></div></div>'
};
for (const [id,name,ms,place,design,results] of catalog) {
  const variants = id === "C" ? ["1 · Radar", "2 · Scansione lineare"]
    : id === "L" ? ["1 · Circuito", "2 · Stella attuale (simulazione)"] : [];
  const labels = results.split("|");
  const select = (name,values) => values.length > 1
    ? `<select aria-label="${name}">${values.map((v,i)=>`<option value="${i}">${v}</option>`).join("")}</select>` : "";
  jump.insertAdjacentHTML("beforeend",`<a href="#CE-${id}">${id}</a>`);
  gallery.insertAdjacentHTML("beforeend",`<article id="CE-${id}"><h2><span>CE-${id}</span>${name}</h2>
    <p class="meta">${design} · ${ms} ms</p>
    <div class="stage" data-id="${id}"><div class="titlebar"><img src="${assets}ike.svg" alt=""> I.K.E. Browser <span>─ □ ×</span></div>
    <div class="navrow"><span aria-hidden="true">‹　›　⟳</span><b>${place}</b></div>
    <div class="scene">${contexts[id] || ""}<div class="drawing" aria-hidden="true"></div></div>
    <div class="output" role="status">${labels[0]}</div></div>
    <div class="controls"><button type="button" class="play">Riproduci</button><button type="button" class="still">Fotogramma</button>
    ${select("Esito simulato",labels)}${select("Variante grafica",variants)}</div></article>`);
  const card = gallery.lastElementChild;
  const stage = card.querySelector(".stage");
  const drawing = card.querySelector(".drawing");
  const output = card.querySelector(".output");
  const outcome = card.querySelector('[aria-label="Esito simulato"]');
  const variant = card.querySelector('[aria-label="Variante grafica"]');
  let timer = null;
  let frame = .52;
  function paint(t) {
    frame = t;
    const color = id === "H" ? "#b5f0ff" : getComputedStyle(stage).getPropertyValue("--ink").trim();
    drawing.innerHTML = svg(id,t,Number(outcome?.value || 0),variant?.value === "1",color);
    if (id === "J") stage.style.setProperty("--knob",`${9+51*clamp(t*1.5)}%`);
  }
  function stop(t=1) {
    clearTimeout(timer);
    timer = null;
    paint(t);
  }
  function play() {
    stop(0);
    if (media.matches || document.hidden) { stop(); return; }
    const start = performance.now();
    const step = () => {
      if (document.hidden || media.matches || !visible(card)) { stop(); return; }
      const t = clamp((performance.now()-start)/ms);
      paint(t);
      timer = t < 1 ? setTimeout(step,id==="H" ? 56 : 34) : null;
    };
    timer = setTimeout(step,id==="H" ? 56 : 34);
  }
  card.querySelector(".play").onclick = play;
  card.querySelector(".still").onclick = () => stop(.52);
  outcome?.addEventListener("change",()=>{output.textContent=labels[Number(outcome.value)]; stop(.52);});
  variant?.addEventListener("change",()=>stop(.52));
  stages.set(card,{stop,refresh:()=>paint(frame),running:()=>timer !== null});
  paint(frame);
}
function visible(card) {
  const box=card.getBoundingClientRect();
  return box.bottom>0 && box.top<innerHeight;
}
const observer = new IntersectionObserver(entries=>{
  for (const entry of entries) {
    const stage = stages.get(entry.target);
    if (!entry.isIntersecting && stage.running()) stage.stop();
  }
});
for (const card of stages.keys()) observer.observe(card);
function cancelActive() {
  for (const stage of stages.values()) if (stage.running()) stage.stop();
}
document.addEventListener("visibilitychange",()=>{if (document.hidden) cancelActive();});
window.addEventListener("pagehide",cancelActive);
media.addEventListener("change",()=>{if (media.matches) cancelActive();});
theme.onchange=()=>{
  document.body.classList.toggle("light",theme.value==="light");
  for (const stage of stages.values()) stage.refresh();
};

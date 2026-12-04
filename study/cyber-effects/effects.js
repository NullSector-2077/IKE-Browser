/* Each renderer returns a bounded SVG drawing at a normalized time. */
const catalog = [
  ["A","Purge",720,"Cancella dati di navigazione","Archivio in frammenti","Completata|Parziale|Fallita|In attesa di conferma"],
  ["B","Core",950,"Aiuto · Controlla aggiornamenti","Microprocessore e piste","Aggiornato|Aggiornamento disponibile|Verifica in corso|Verifica fallita"],
  ["C","Scanner",850,"Ripara questo sito","Radar di compatibilità","Causa probabile rilevata|Nessuna causa identificata|Diagnosi in corso|Diagnosi non disponibile"],
  ["D","Ghost",600,"Nuova finestra privata","Portale ottagonale","Navigazione privata"],
  ["E","Decode",500,"I.K.E. Translation Engine","Glifi sintetici → sigla della lingua","Primi blocchi ricevuti · IT|Primi blocchi ricevuti · DE"],
  ["F","Vault",420,"Gestore delle password","Lucchetto a segmenti","Sbloccato|Bloccato"],
  ["G","Matrix",380,"Condividi · Codice QR","Moduli decorativi fuori dal codice","QR di esempio disponibile"],
  ["H","Network",1250,"Nuova scheda","Impulsi sulla mappa ufficiale","Mappa decorativa"],
  ["I","Data Transfer",300,"Download","Impulso sulla riga del file","In corso · avanzamento di esempio 62%"],
  ["J","Energy Switch",180,"Impostazioni · Aspetto","Scarica contenuta nella pista","Attivo"],
  ["K","Tab Restore",250,"Barra delle schede","Accensione del bordo della scheda","Scheda riattivata"],
  ["L","Bookmark Circuit",300,"Barra degli indirizzi","Piste verso la stella","Preferito aggiunto"],
  ["M","Digital Seal",400,"Esporta preferiti","Sigillo a segmenti combacianti","File esportato"],
  ["N","Kontrol HUD",500,"I.K.E. Kontrol","Terminali dei grafici in sequenza","Conteggi di esempio invariati"]
];
const clamp = t => Math.max(0, Math.min(1, t));
const path = (d, extra="") => `<path d="${d}" ${extra}/>`;
const dot = (x,y,r=3, extra="") => `<circle cx="${x}" cy="${y}" r="${r}" ${extra}/>`;
const rect = (x,y,w,h, extra="") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${extra}/>`;
const group = (s, extra="") => `<g ${extra}>${s}</g>`;
const oct = (x,y,r,extra="") => {
  const b = r * .42;
  return path(`M${x-b} ${y-r}h${2*b}l${r-b} ${r-b}v${2*b}l-${r-b} ${r-b}h-${2*b}l-${r-b} -${r-b}v-${2*b}z`,extra);
};
const fill = 'fill="currentColor" stroke="none"';
const points = (count, f) => Array.from({length:count}, (_,i)=>f(i)).join("");
const star = "M167 35l4 9 10 1-7 7 2 10-9-5-9 5 2-10-7-7 10-1z";
function render(id,t,state=0,alt=false) {
  const glow = Math.sin(Math.PI*t);
  const alpha = n => `opacity="${clamp(n)}"`;
  switch(id) {
    case "A": {
      const confirmed = state < 2;
      return group(path("M127 37h66v14h-66z M133 51v36h54V51 M153 62h14" ), alpha(state===0 ? 1-t : .75))
        + (confirmed ? points(state===1 ? 12 : 24,i=>{
          const x=136+i%8*7, y=54+Math.floor(i/8)*10;
          const sign=x<160?-1:1;
          return rect(x+sign*t*(i%5+1)*11,y-t*(i%7-2)*9,4,4,`${fill} ${alpha(1-t*t)}`);
        }) : state===2 ? path("M152 71l16 16m0-16-16 16") : path("M153 70h14m-7-7v14"));
    }
    case "B":
      return oct(160,60,24)+oct(160,60,10,alpha(.3+.7*glow))
        + points(12,i=>{
          const y=38+i%6*9, left=i<6, x=left?135:185, end=left?88+(i%3)*7:232-(i%3)*7;
          const p=clamp(t*2-(i%6)/5);
          return path(`M${x} ${y}H${end}`,alpha(.18))+path(`M${x} ${y}H${x+(end-x)*p}`)+dot(end,y,2,alpha(p));
        });
    case "C": {
      const sweep = alt
        ? path(`M119 ${22+76*t}h82`,alpha(glow))
        : path(`M160 60l${39*Math.cos(6.28*t)} ${39*Math.sin(6.28*t)}`,alpha(glow));
      return state===3 ? oct(160,60,34,alpha(.4))+path("M146 60h28") :
        oct(160,60,42,alpha(.5))+dot(160,60,30,alpha(.25))
        +path("M117 60h86M160 18v84M145 34q-16 27 0 52m30-52q16 27 0 52",alpha(.25))+sweep
        +(state===0 ? dot(176,43,4,`${fill} ${alpha(t)}`) : "");
    }
    case "D":
      return points(3,i=>oct(160,60,(49-i*9)*(.84+.16*glow),`stroke-dasharray="${18+i*5} 8" ${alpha(glow*(1-i*.22))} transform="rotate(${(i-1)*25*(1-t)} 160 60)"`))
        + path("M124 60h-24m96 0h24",alpha(glow));
    case "E": {
      const glyphs=["⟐","⋮","⊹","∷","⟋","⊡","⌁"];
      const lang=state===1?"DE":"IT";
      return points(10,i=>`<text x="${60+22*i}" y="${66+(i%2?7:-7)*glow}" font-family="monospace" font-size="17" ${fill} ${alpha(i===4||i===5?1:1-t)}>${t>.46 && (i===4||i===5)?lang[i-4]:glyphs[(i+Math.floor(t*4))%7]}</text>`)
        +path(`M130 80h${60*t}`,alpha(glow));
    }
    case "F": {
      const open=state===1?1-t:t;
      return oct(160,73,25)+path("M145 52V38a15 15 0 0 1 30 0v13",`transform="translate(${open*10} ${-open*9}) rotate(${open*24} 172 49)"`)
        +path("M160 71v11 M135 73h-21l-9-9H90 M185 73h21l9-9h15",alpha(.4+.6*glow))+dot(160,68,3,fill);
    }
    case "G":
      return points(20,i=>{
        const row=i%2, x=i<10?69+28*row:246-28*row, y=22+19*(i%5);
        const arrive=clamp(t*1.6-(i%5)*.11);
        return rect(x+(i<10?-1:1)*(1-arrive)*19,y+(1-arrive)*8,5,5,`${fill} ${alpha(arrive*(1-t))}`);
      });
    case "H": {
      // Coordinates match the 640 × 360 view of the official wallpaper.
      const routes=[[77,105,159,74,244,171],[137,194,204,107,299,198],[243,171,351,80,399,147],[213,246,285,173,375,213],[374,213,442,264,618,334]];
      return points(routes.length,i=>{
        const [x,y,cx,cy,ex,ey]=routes[i];
        const p=clamp(t*1.65-i*.14), q=1-p;
        return path(`M${x} ${y}Q${cx} ${cy} ${ex} ${ey}`,alpha(glow*.4))
          +dot(q*q*x+2*q*p*cx+p*p*ex,q*q*y+2*q*p*cy+p*p*ey,3.8,`${fill} ${alpha(Math.sin(Math.PI*p))}`);
      });
    }
    case "I": return path(`M${38+143*t} 61h${24*glow}`,`stroke-width="5" ${alpha(glow)}`);
    case "J": return path(`M${131+12*t} 60h7l4-4h5l5 8h7l5-4h8`,alpha(glow));
    case "K": return path(`M160 53h-${93*t}l-9 9m9-9h0 M160 53h${93*t}l9 9`,alpha(glow))+dot(160,53,2,`${fill} ${alpha(glow)}`);
    case "L":
      if (alt) return path(star,`transform="translate(167 50) scale(${1+.28*glow}) translate(-167 -50)" ${fill}`);
      return path(star,fill) + path(`M60 72h46l18-18h${27*t}m113-20h-45l-18 17h-${18*t}`,alpha(glow))+dot(60,72,3,alpha(glow))+dot(264,34,3,alpha(glow));
    case "M":
      return group(group(path("M142 32h36l13 13v13M129 62v13l13 13h36"),`transform="translate(${(1-t)*20} ${(t-1)*11})"`)
        +group(path("M191 62v13l-13 13M129 58V45l13-13"),`transform="translate(${(t-1)*20} ${(1-t)*11})"`)
        +path("M145 60h30m-25 8h20m-16-16h12",alpha(t)),alpha(t < .8 ? 1 : (1-t)*5));
    case "N":
      return points(3,i=>{
        const pad=[210,174,132][i], y=30+30*i;
        const lit=Math.sin(Math.PI*clamp(t*2-i*.40));
        return oct(pad,y,5+5*lit,alpha(lit));
      });
    default: return "";
  }
}
function svg(id,t,state=0,alt=false,color="#65c2ef") {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${id==="H"?"0 0 640 360":"0 0 320 120"}" fill="none" color="${color}" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${render(id,t,state,alt)}</svg>`;
}
if (typeof module !== "undefined") module.exports = {catalog, svg};

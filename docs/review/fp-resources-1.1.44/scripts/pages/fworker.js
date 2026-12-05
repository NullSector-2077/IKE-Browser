
function run(names){
  var c = new OffscreenCanvas(10, 10), x = c.getContext('2d'), s = 'mmmmmmmmmmlli1WQ@#%&ABCxyz', out = [];
  function w(f){ x.font = '72px ' + f; return x.measureText(s).width; }
  var base = {}; ['monospace','serif','sans-serif'].forEach(function(b){ base[b] = w(b); });
  names.forEach(function(n){ ['monospace','serif','sans-serif'].some(function(b){
    if (w("'" + n.replace(/'/g,'') + "'," + b) !== base[b]) { out.push(n); return true; } return false; }); });
  return out;
}
self.onmessage = function(e){ self.postMessage(run(e.data)); };
self.onconnect = function(e){ var p = e.ports[0]; p.onmessage = function(ev){ p.postMessage(run(ev.data)); }; };

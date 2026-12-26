"""Visor de recorrido: convierte un log CSV en una pagina HTML para "reproducir"
el viaje como si hubieras estado mirando el tablero en el camino.

- Lecturas en vivo (RPM, los dos O2, temperatura, acelerador, MAP, avance, IAC...).
- Reproduccion con play/pausa y velocidad, barra para moverte, y marcas en los jalones
  (momentos a fondo, TPS alto).
- Todo local, sin internet ni librerias. Se abre solo en el navegador.

Uso:
    python3 tools/ver_recorrido.py pc/logs/xj_XXXX.csv
    python3 tools/ver_recorrido.py pc/logs/xj_XXXX.csv --salida mi_viaje.html
"""

import argparse
import csv
import json
import math
import sys

# columna -> (etiqueta, color, min, max o None=auto, linea_ref o None)
PANELES = [
    ("Engine speed (rpm)",            ("RPM",            "#d8382a", 0, 5500, None)),
    ("Vehicle speed (mph)",           ("Velocidad (mph)","#0a9a9a", 0, None, None)),
    ("Upstream O2 sensor (V)",        ("O2 banco 1 (V)", "#e8700a", 0, 1.0, 0.45)),
    ("PID 2F (V)",                    ("O2 banco 2 (V)", "#1f6fb4", 0, 1.0, 0.45)),
    ("Coolant temp (°F)",             ("Temp motor (F)", "#b22222", None, None, None)),
    ("Throttle position sensor (V)",  ("Acelerador (V)", "#2a9d3a", 0, None, None)),
    ("MAP (manifold pressure) (psi)", ("MAP (psi)",      "#9b1fb4", None, None, None)),
    ("Spark advance (deg)",           ("Avance (deg)",   "#a06000", None, None, None)),
    ("Target IAC position (steps)",   ("IAC (pasos)",    "#666666", None, None, None)),
    ("Battery voltage (V)",           ("Bateria (V)",    "#2a7d2a", None, None, None)),
    ("PID 10 (raw)",                  ("Inyector 0x10",  "#c71585", None, None, None)),
]


def num(s):
    try: return float(s)
    except (TypeError, ValueError): return None


def main():
    p = argparse.ArgumentParser(description="Visor de recorrido del Viper (reproduce un log)")
    p.add_argument("log", help="CSV grabado (pc/logs/xj_XXXX.csv)")
    p.add_argument("--salida", help="ruta del HTML (por defecto, al lado del log)")
    p.add_argument("--sin-abrir", action="store_true", help="no abrir el navegador al terminar")
    args = p.parse_args()

    filas = list(csv.DictReader(open(args.log, encoding="utf-8")))
    if not filas:
        sys.exit("El archivo no tiene filas.")
    cols = filas[0].keys()

    t = [num(r.get("elapsed_s")) for r in filas]
    # reloj HH:MM:SS desde la columna time si existe
    reloj = []
    for r in filas:
        tm = r.get("time", "") or ""
        reloj.append(tm[11:19] if len(tm) >= 19 else "")

    paneles = []
    for col, (lab, color, mn, mx, ref) in PANELES:
        if col in cols:
            vals = [num(r.get(col)) for r in filas]
            if any(v is not None for v in vals):
                paneles.append({"label": lab, "color": color, "min": mn, "max": mx,
                                "ref": ref, "v": [round(v, 2) if v is not None else None for v in vals]})

    # marcas de jalones: TPS alto (a fondo)
    tps = [num(r.get("Throttle position sensor (V)")) for r in filas]
    marcas = []
    prev = False
    for i, x in enumerate(tps):
        hot = x is not None and x > 2.3
        if hot and not prev:
            marcas.append(i)
        prev = hot

    data = {"t": [round(x, 1) if x is not None else None for x in t],
            "reloj": reloj, "paneles": paneles, "marcas": marcas,
            "archivo": args.log}

    salida = args.salida or (args.log[:-4] if args.log.lower().endswith(".csv") else args.log) + "_viaje.html"
    open(salida, "w", encoding="utf-8").write(HTML.replace("/*DATA*/", json.dumps(data)))
    print(f"Visor guardado en: {salida}")
    if not args.sin_abrir:
        try:
            import os
            if sys.platform.startswith("win"):
                os.startfile(salida)
        except Exception:
            pass


HTML = r"""<!doctype html><html lang="es"><meta charset="utf-8">
<title>Visor de recorrido — Viper</title>
<style>
 body{margin:0;background:#111;color:#eee;font-family:Arial,Helvetica,sans-serif}
 #top{position:sticky;top:0;background:#1a1a1a;padding:8px 12px;border-bottom:1px solid #333;z-index:5}
 #ctrls{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
 button,select{font-size:16px;padding:6px 12px;background:#2b2b2b;color:#eee;border:1px solid #444;border-radius:6px;cursor:pointer}
 #scrub{flex:1;min-width:200px}
 #reloj{font-size:22px;font-weight:bold;min-width:95px}
 #tiles{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
 .tile{background:#222;border:1px solid #383838;border-radius:8px;padding:6px 10px;min-width:95px}
 .tile .lab{font-size:12px;color:#aaa}
 .tile .val{font-size:22px;font-weight:bold}
 #panels{padding:6px 12px 40px}
 .panel{margin:6px 0}
 .panel .lab{font-size:13px;color:#bbb;margin:2px 0}
 canvas{width:100%;height:90px;display:block;background:#181818;border:1px solid #2a2a2a;border-radius:6px;touch-action:none}
</style>
<div id="top">
 <div id="ctrls">
  <button id="play">► Play</button>
  <span>Velocidad:</span>
  <select id="speed"><option value="10">10x</option><option value="30">30x</option><option value="60" selected>60x</option><option value="120">120x</option><option value="300">300x</option></select>
  <span id="reloj">--:--:--</span>
  <input id="scrub" type="range" min="0" value="0" step="1">
  <button id="prevM">◀ jalón</button><button id="nextM">jalón ▶</button>
 </div>
 <div id="tiles"></div>
</div>
<div id="panels"></div>
<script>
const D=/*DATA*/;
const N=D.t.length;
let cur=0, playing=false, speed=60, lastTs=null;
const tiles=document.getElementById('tiles'), panelsDiv=document.getElementById('panels');
const scrub=document.getElementById('scrub'); scrub.max=N-1;
const relojEl=document.getElementById('reloj');

// construir tiles + paneles
const canvases=[];
D.paneles.forEach((p,pi)=>{
  const tl=document.createElement('div'); tl.className='tile';
  tl.innerHTML='<div class="lab">'+p.label+'</div><div class="val" id="tv'+pi+'" style="color:'+p.color+'">--</div>';
  tiles.appendChild(tl);
  const pd=document.createElement('div'); pd.className='panel';
  pd.innerHTML='<div class="lab">'+p.label+'</div>';
  const c=document.createElement('canvas'); pd.appendChild(c); panelsDiv.appendChild(pd);
  canvases.push(c);
});

function rangeOf(p){
  let mn=p.min, mx=p.max;
  if(mn===null||mx===null){
    let lo=Infinity,hi=-Infinity;
    for(const v of p.v){ if(v!==null){ if(v<lo)lo=v; if(v>hi)hi=v; } }
    if(!isFinite(lo)){lo=0;hi=1;}
    if(p.min===null) mn=lo-(hi-lo)*0.1||0;
    if(p.max===null) mx=hi+(hi-lo)*0.1||1;
    if(mn===mx){mn-=1;mx+=1;}
  }
  return [mn,mx];
}
const bases=[]; // ImageData cacheada por panel
function drawBase(){
  bases.length=0;
  D.paneles.forEach((p,pi)=>{
    const c=canvases[pi], dpr=window.devicePixelRatio||1;
    c.width=c.clientWidth*dpr; c.height=c.clientHeight*dpr;
    const ctx=c.getContext('2d'); ctx.scale(dpr,dpr);
    const W=c.clientWidth,H=c.clientHeight, [mn,mx]=rangeOf(p);
    ctx.clearRect(0,0,W,H);
    const X=i=>i/(N-1)*W, Y=v=>H-(v-mn)/(mx-mn)*(H-6)-3;
    // linea de referencia
    if(p.ref!==null){ ctx.strokeStyle='#555';ctx.setLineDash([4,4]);ctx.beginPath();ctx.moveTo(0,Y(p.ref));ctx.lineTo(W,Y(p.ref));ctx.stroke();ctx.setLineDash([]); }
    // marcas de jalones
    ctx.strokeStyle='rgba(255,220,0,.25)';
    for(const m of D.marcas){ const x=X(m); ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke(); }
    // trace
    ctx.strokeStyle=p.color;ctx.lineWidth=1.3;ctx.beginPath();let pen=false;
    for(let i=0;i<N;i++){ const v=p.v[i]; if(v===null){pen=false;continue;} const x=X(i),y=Y(v); if(!pen){ctx.moveTo(x,y);pen=true;}else ctx.lineTo(x,y);}
    ctx.stroke();
    // etiquetas min/max
    ctx.fillStyle='#777';ctx.font='10px Arial';ctx.fillText(mx.toFixed(mx<10?1:0),2,10);ctx.fillText(mn.toFixed(mn<10?1:0),2,H-2);
    bases.push(ctx.getImageData(0,0,c.width,c.height));
  });
}
function lastVal(pi,i){ const v=D.paneles[pi].v; for(let k=i;k>=0;k--){ if(v[k]!==null) return v[k]; } return null; }
function render(){
  relojEl.textContent=D.reloj[cur]||('t='+D.t[cur]+'s');
  D.paneles.forEach((p,pi)=>{
    const c=canvases[pi], ctx=c.getContext('2d'), dpr=window.devicePixelRatio||1;
    ctx.putImageData(bases[pi],0,0);
    ctx.save();ctx.scale(dpr,dpr);
    const W=c.clientWidth,H=c.clientHeight,[mn,mx]=rangeOf(p);
    const x=cur/(N-1)*W;
    ctx.strokeStyle='#fff';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();
    const v=lastVal(pi,cur);
    if(v!==null){ const y=H-(v-mn)/(mx-mn)*(H-6)-3; ctx.fillStyle=p.color;ctx.beginPath();ctx.arc(x,y,3.5,0,7);ctx.fill(); }
    ctx.restore();
    const tv=document.getElementById('tv'+pi); tv.textContent=(v===null?'--':v);
  });
  scrub.value=cur;
}
function setCur(i){ cur=Math.max(0,Math.min(N-1,i|0)); render(); }

document.getElementById('play').onclick=function(){ playing=!playing; this.textContent=playing?'❚❚ Pausa':'► Play'; lastTs=null; if(playing)requestAnimationFrame(loop); };
document.getElementById('speed').onchange=function(){ speed=+this.value; };
scrub.oninput=function(){ setCur(+this.value); };
document.getElementById('nextM').onclick=()=>{ for(const m of D.marcas){ if(m>cur){setCur(m);return;} } };
document.getElementById('prevM').onclick=()=>{ for(let k=D.marcas.length-1;k>=0;k--){ if(D.marcas[k]<cur){setCur(D.marcas[k]);return;} } };
canvases.forEach(c=>{ const pick=e=>{ const r=c.getBoundingClientRect(); const xx=((e.touches?e.touches[0].clientX:e.clientX)-r.left)/r.width; setCur(xx*(N-1)); };
  c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);pick(e);}; c.onpointermove=e=>{if(e.buttons)pick(e);}; });
function loop(ts){
  if(!playing)return;
  if(lastTs!==null){
    const dtReal=(ts-lastTs)/1000; // s
    // avanzar en tiempo del log
    let tgt=(D.t[cur]||0)+dtReal*speed;
    let i=cur; while(i<N-1 && (D.t[i]||0)<tgt) i++;
    if(i>=N-1){ setCur(N-1); playing=false; document.getElementById('play').textContent='► Play'; return; }
    setCur(i);
  }
  lastTs=ts; requestAnimationFrame(loop);
}
function init(){ drawBase(); setCur(0); }
window.addEventListener('resize',()=>{ drawBase(); render(); });
init();
</script></html>"""


if __name__ == "__main__":
    main()

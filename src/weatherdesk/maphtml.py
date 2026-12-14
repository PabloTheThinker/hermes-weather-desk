"""Generate brand-neutral interactive map HTML (user sites + tracks + radar)."""
from __future__ import annotations

import json
from typing import Any


def build_map_html(
    *,
    sites: list[dict],
    alerts: dict,
    severe_tracks: list[dict],
    tropical: list[dict],
    rainviewer: dict | None,
    hist_chips: list[dict],
    replay: list[dict],
    theme: str = "neutral",
) -> str:
    primary = sites[0] if sites else {"lat": 0.0, "lon": 0.0, "label": "Home"}
    frames = (rainviewer or {}).get("frames") or []
    host = (rainviewer or {}).get("host") or ""
    provider = (rainviewer or {}).get("provider") or "rainviewer"
    frame_labels = [fr.get("time") for fr in frames]
    frame_paths = [fr.get("path") for fr in frames]

    # Neutral tokens — no house brand chrome
    css_vars = """
:root {
  --bg:#0b0f14; --ink:#e8eef5; --mute:#8b9bb0; --accent:#4aa3ff;
  --warn:#e85d5d; --watch:#e0a84a; --glass:rgba(12,16,22,.82);
  --safe-b:env(safe-area-inset-bottom,0px);
}"""
    if theme == "dark-amber":
        css_vars = css_vars.replace("#4aa3ff", "#deab42")  # only if user opts in

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"/>
<title>Hermes Weather Desk</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
{css_vars}
* {{ box-sizing:border-box; }}
html,body,#map {{ margin:0; height:100%; background:var(--bg); color:var(--ink); font:14px/1.35 system-ui,sans-serif; }}
.glass {{ background:var(--glass); backdrop-filter:blur(10px); border:1px solid rgba(255,255,255,.08); border-radius:12px; }}
#top {{ position:fixed; left:10px; right:10px; top:10px; z-index:1000; padding:10px 12px; }}
#top h1 {{ margin:0; font-size:15px; font-weight:650; }}
#chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; }}
.chip {{ font-size:11px; padding:3px 8px; border-radius:999px; background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.1); }}
#timeline {{ position:fixed; left:10px; right:10px; bottom:calc(12px + var(--safe-b)); z-index:1000; padding:10px; display:grid; gap:6px; }}
#timeline input {{ width:100%; }}
#play {{ width:72px; border:0; border-radius:8px; padding:8px; background:var(--accent); color:#041018; font-weight:700; }}
#fabs {{ position:fixed; right:12px; bottom:calc(110px + var(--safe-b)); z-index:1000; display:flex; flex-direction:column; gap:8px; }}
.fab {{ width:44px; height:44px; border-radius:50%; border:0; background:var(--glass); color:var(--ink); font-size:18px; }}
.track-label {{ background:rgba(0,0,0,.65); color:#fff; padding:1px 6px; border-radius:6px; font-size:10px; white-space:nowrap; }}
.track-label.now {{ background:var(--warn); }}
.pin {{ background:var(--accent); color:#041018; width:28px; height:28px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:11px; border:2px solid #fff; }}
@media (min-width:900px) {{
  #top {{ right:320px; }}
  #timeline {{ right:320px; }}
  #sheet {{ position:fixed; top:10px; right:10px; bottom:10px; width:300px; z-index:1000; padding:14px; overflow:auto; }}
}}
@media (max-width:899px) {{
  #sheet {{ position:fixed; left:0; right:0; bottom:0; z-index:1100; padding:14px 14px calc(16px + var(--safe-b)); transform:translateY(110%); transition:.2s; max-height:55vh; }}
  #sheet.open {{ transform:translateY(0); }}
  #scrim {{ position:fixed; inset:0; background:rgba(0,0,0,.45); z-index:1050; display:none; }}
  #scrim.open {{ display:block; }}
}}
</style>
</head>
<body>
<div id="top" class="glass">
  <h1>Hermes Weather Desk</h1>
  <div id="chips"></div>
</div>
<div id="scrim"></div>
<aside id="sheet" class="glass">
  <h2 style="margin:0 0 8px;font-size:14px">Layers</h2>
  <label><input type="checkbox" data-layer="radar" checked/> Radar</label><br/>
  <label><input type="checkbox" data-layer="alerts" checked/> Alerts</label><br/>
  <label><input type="checkbox" data-layer="track" checked/> Severe / tropical tracks</label><br/>
  <label><input type="checkbox" data-layer="sites" checked/> Your sites</label>
  <p style="color:var(--mute);font-size:12px;margin-top:10px">Play scrubs radar + nearest saved track (local history). Sites come from your config only.</p>
</aside>
<div id="fabs">
  <button class="fab" type="button" id="btnLayers" title="Layers">☰</button>
  <button class="fab" type="button" id="btnLocate" title="Share GPS (consent)">◎</button>
  <button class="fab" type="button" id="btnFit" title="Fit">⌖</button>
</div>
<div id="timeline" class="glass">
  <div style="display:flex;gap:8px;align-items:center">
    <button id="play" type="button">Play</button>
    <input id="frame" type="range" min="0" max="{max(0,len(frames)-1)}" value="{max(0,len(frames)-1)}"/>
  </div>
  <div id="ftime" style="font-size:11px;color:var(--mute)">—</div>
  <input id="trackHist" type="range" min="0" max="{max(0,len(hist_chips)-1)}" value="{max(0,len(hist_chips)-1)}"/>
  <div id="thist" style="font-size:11px;color:var(--mute)">Track history</div>
</div>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const sites = {json.dumps(sites)};
const alerts = {json.dumps(alerts)};
const severeTracks = {json.dumps(severe_tracks)};
const tropical = {json.dumps(tropical)};
const histTracks = {json.dumps(hist_chips)};
const replay = {json.dumps(replay)};
const host = {json.dumps(host)};
const provider = {json.dumps(provider)};
const frames = {json.dumps(frame_paths)};
const frameTimes = {json.dumps(frame_labels)};
const primary = sites[0] || {{lat:0,lon:0}};

const map = L.map('map', {{zoomControl:false, maxZoom:15, minZoom:3}}).setView([primary.lat, primary.lon], 8);
const sat = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
  maxZoom:18, attribution:'Esri · NWS · NHC · RainViewer · Hermes Weather Desk'
}});
sat.addTo(map);
const layers = {{ radar:null, alerts:null, track:L.layerGroup(), sites:L.layerGroup() }};
let radar=null, playing=false, playTimer=null;

function setFrame(i){{
  if(radar) map.removeLayer(radar);
  if(provider==='rainviewer' && host && frames.length){{
    radar=L.tileLayer(host+frames[i]+'/256/{{z}}/{{x}}/{{y}}/2/1_1.png', {{
      opacity:0.65, maxZoom:15, maxNativeZoom:7, tileSize:256
    }});
    const ts=frameTimes[i];
    document.getElementById('ftime').textContent = ts ? new Date(ts*1000).toLocaleString() : '';
  }} else {{
    radar=L.tileLayer('https://mesonet.agron.iastate.edu/cache/tile.py/1.0.0/nexrad-n0q-900913/{{z}}/{{x}}/{{y}}.png', {{
      opacity:0.65, maxZoom:15, maxNativeZoom:10
    }});
    document.getElementById('ftime').textContent='Mesonet NEXRAD';
  }}
  layers.radar=radar;
  if(document.querySelector('[data-layer=radar]').checked) radar.addTo(map);
}}
setFrame(frames.length?frames.length-1:0);

function drawTrackList(list){{
  layers.track.clearLayers();
  const chips=document.getElementById('chips');
  chips.innerHTML='';
  list.forEach(t => {{
    const m=t.motion||{{}};
    const pts=t.points||[];
    chips.innerHTML += `<span class="chip"><b>${{m.cardinal||''}}</b> ${{m.bearing_deg||''}}° · ${{m.speed_mph||m.event||''}}</span>`;
    if(pts.length){{
      const ll=pts.map(p=>[p.lat,p.lon]);
      layers.track.addLayer(L.polyline(ll,{{color:'#041018',weight:6,opacity:.35}}));
      layers.track.addLayer(L.polyline(ll,{{color:'#4aa3ff',weight:3}}));
      pts.forEach(p=>layers.track.addLayer(L.marker([p.lat,p.lon],{{
        icon:L.divIcon({{className:'', html:`<div class="track-label ${{p.t_min===0||p.t_hour===0?'now':''}}">${{p.label}}</div>`, iconSize:[48,18], iconAnchor:[24,9]}})
      }})));
    }}
  }});
  tropical.forEach(t => {{
    if(!t.points) return;
    const ll=t.points.map(p=>[p.lat,p.lon]);
    layers.track.addLayer(L.polyline(ll,{{color:'#e0a84a',weight:3,dashArray:'6 6'}}));
  }});
}}
drawTrackList(severeTracks);
layers.track.addTo(map);

sites.forEach((s,i) => {{
  const initials=(s.label||'S').slice(0,2).toUpperCase();
  layers.sites.addLayer(L.marker([s.lat,s.lon],{{
    icon:L.divIcon({{className:'', html:`<div class="pin">${{initials}}</div>`, iconSize:[28,28], iconAnchor:[14,14]}})
  }}).bindPopup(`<b>${{s.label||'Site'}}</b>`));
}});
layers.sites.addTo(map);

layers.alerts=L.geoJSON(alerts, {{
  style: f => {{
    const ev=(f.properties.event||'').toLowerCase();
    if(ev.includes('tornado warning')) return {{color:'#e85d5d', weight:2, fillOpacity:0.25}};
    if(ev.includes('tornado watch')) return {{color:'#e0a84a', weight:1.5, dashArray:'4 6', fillOpacity:0.08}};
    if(ev.includes('hurricane')||ev.includes('tropical')) return {{color:'#e0a84a', weight:2, fillOpacity:0.12}};
    return {{color:'#8b9bb0', weight:1, fillOpacity:0.05}};
  }},
  onEachFeature:(f,l)=>l.bindPopup(`<b>${{f.properties.event||''}}</b><br>${{f.properties.headline||''}}`)
}});
layers.alerts.addTo(map);

function nearestReplayTrack(unixTs){{
  if(!replay.length||!unixTs) return null;
  let best=null, bestD=1e18;
  for(const snap of replay){{
    const d=Math.abs((snap.ts||0)-unixTs);
    if(d<bestD){{ bestD=d; best=snap; }}
  }}
  if(!best||!(best.tracks||[]).length) return null;
  return best.tracks[0];
}}
function onFrame(i){{
  setFrame(i);
  const ts=frameTimes[i];
  const tr=nearestReplayTrack(ts);
  if(tr){{
    drawTrackList([{{motion:tr, points: null}}]); // rebuild from motion below
    // project client-side if points missing
    if(!tr.points && tr.lat!=null){{
      // leave severeTracks if projection unavailable
    }}
  }}
}}
document.getElementById('frame').addEventListener('input', e => onFrame(+e.target.value));
document.getElementById('play').addEventListener('click', () => {{
  playing=!playing;
  document.getElementById('play').textContent = playing ? 'Pause' : 'Play';
  if(playing){{
    playTimer=setInterval(() => {{
      const el=document.getElementById('frame');
      if(!frames.length) return;
      let v=+el.value+1; if(v>+el.max) v=0; el.value=v; onFrame(v);
    }}, 650);
  }} else clearInterval(playTimer);
}});

document.getElementById('trackHist').addEventListener('input', e => {{
  const i=+e.target.value;
  const h=histTracks[i];
  if(!h) return;
  document.getElementById('thist').textContent = `THEN ${{h.captured_at||h.time||''}} · ${{h.event||''}} · ${{h.cardinal||''}} ${{h.bearing_deg||''}}°`;
}});

document.querySelectorAll('[data-layer]').forEach(el => el.addEventListener('change', () => {{
  const name=el.getAttribute('data-layer');
  const lyr=layers[name];
  if(!lyr) return;
  if(el.checked) lyr.addTo(map); else map.removeLayer(lyr);
}}));

const sheet=document.getElementById('sheet');
const scrim=document.getElementById('scrim');
document.getElementById('btnLayers').onclick=()=>{{
  const on=!sheet.classList.contains('open');
  sheet.classList.toggle('open', on); scrim.classList.toggle('open', on);
}};
scrim.onclick=()=>{{ sheet.classList.remove('open'); scrim.classList.remove('open'); }};
document.getElementById('btnFit').onclick=()=>{{
  const b=L.latLngBounds(sites.map(s=>[s.lat,s.lon]));
  map.fitBounds(b.pad(0.35), {{maxZoom:10}});
}};
document.getElementById('btnLocate').onclick=()=>{{
  if(!navigator.geolocation) return alert('Geolocation unavailable');
  navigator.geolocation.getCurrentPosition(async pos => {{
    const body={{lat:pos.coords.latitude, lon:pos.coords.longitude, accuracy_m:pos.coords.accuracy, source:'browser'}};
    const token=(window.localStorage.getItem('weatherdesk_locate_token')||'');
    await fetch('/api/locate', {{method:'POST', headers:{{'Content-Type':'application/json','Authorization':'Bearer '+token}}, body:JSON.stringify(body)}});
    L.circleMarker([body.lat,body.lon],{{radius:8,color:'#4aa3ff'}}).addTo(map).bindPopup('YOU').openPopup();
  }}, err => alert(err.message), {{enableHighAccuracy:true, timeout:15000}});
}};
</script>
</body>
</html>
"""

#!/usr/bin/env bash
# Post-deploy smoke check for egxlens.github.io/app
# Run from the tools box (it needs the `tools` CLI and jq):
#   bash scripts/smoke.sh
# Exits 0 when the site is healthy, 1 with a loud FAIL line otherwise.
set -u
BASE="https://egxlens.github.io/app"
fail=0
say(){ printf '%s\n' "$*"; }

# 1) the three version places must agree
VJ=$(curl -s "$BASE/version.json?t=$RANDOM" 2>/dev/null)
if [ -z "$VJ" ]; then VJ=$(tools web_fetch --url "$BASE/version.json" --json | jq -r '.[0].text'); fi
V=$(printf '%s' "$VJ" | jq -r '.v // empty' 2>/dev/null)
HTML=$(tools web_fetch --url "$BASE/index.html" --json | jq -r '.[0].text')
EGX=$(printf '%s' "$HTML" | grep -o "EGX_VER='[^']*'" | head -1 | sed "s/EGX_VER='//;s/'//")
CSS=$(printf '%s' "$HTML" | grep -o "app\.css?v=[0-9.]*" | head -1 | sed 's/.*v=//')
say "version.json=$V  EGX_VER=$EGX  app.css=$CSS"
if [ -z "$V" ] || [ "$V" != "$EGX" ] || [ "$V" != "$CSS" ]; then
  say "FAIL: the three version places disagree"; fail=1
fi

# 2) the chart must render, with candles, on more than one stock
L=$(tools cloud_browser_scheduler acquire --config config-h --task-description "smoke check $V" --json | jq -r .lease_id)
if [ -z "$L" ] || [ "$L" = "null" ]; then say "FAIL: could not get a browser lease"; exit 1; fi
tools cloud_browser navigate --lease-id "$L" --url "$BASE/?v=$(date +%s)" --json >/dev/null

for SYM in COMI HRHO; do
  JS=$(cat <<EOF
(async function(){
  try{
    var old=document.getElementById('smoke'); if(old)old.remove();
    var f=document.createElement('iframe'); f.id='smoke';
    f.style.cssText='position:fixed;left:0;top:0;width:430px;height:715px;border:0;z-index:999999;background:#000';
    document.body.appendChild(f);
    f.src='$BASE/?v='+Date.now();
    await new Promise(r=>{f.onload=r;setTimeout(r,9000);});
    await new Promise(r=>setTimeout(r,800));
    var d=f.contentDocument,w=f.contentWindow;
    w.sessionStorage.setItem('egx_view_v1', JSON.stringify({tab:'chart',sym:'$SYM',menu:false,mp:null,scroll:0}));
    w.location.reload();
    await new Promise(r=>setTimeout(r,8000));
    d=f.contentDocument;
    return JSON.stringify({
      sym:'$SYM',
      chart:!!d.querySelector('.egx-chart'),
      candles:d.querySelectorAll('.egx-chart svg rect').length,
      guard:!!d.getElementById('egx-cherr')
    });
  }catch(e){return JSON.stringify({sym:'$SYM',err:String(e&&e.message)});}
})()
EOF
)
  OUT=$(tools cloud_browser execute-js --lease-id "$L" --script "$JS" --json | jq -r '.content // .result // .')
  say "chart[$SYM] $OUT"
  case "$OUT" in
    *'"chart":true'*) : ;;
    *) say "FAIL: chart missing on $SYM"; fail=1 ;;
  esac
  N=$(printf '%s' "$OUT" | jq -r '.candles // 0' 2>/dev/null)
  if [ "${N:-0}" -lt 50 ]; then say "FAIL: only ${N:-0} candles on $SYM (need 50+)"; fail=1; fi
done

tools cloud_browser report --lease-id "$L" --website egxlens.github.io --outcome success --did found --json >/dev/null
tools cloud_browser_scheduler release --lease-id "$L" --json >/dev/null

if [ "$fail" -ne 0 ]; then
  say "=====================  SMOKE FAILED  ====================="
  say "Roll back now: git checkout rb-<previous> -- . && push, then re-run this check."
  exit 1
fi
say "SMOKE OK — $V serves, the chart draws on COMI and HRHO."

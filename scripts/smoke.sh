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
L0=$(tools cloud_browser_scheduler acquire --config config-h --task-description "smoke version $V" --json | jq -r .lease_id)
tools cloud_browser navigate --lease-id "$L0" --url "$BASE/?v=$(date +%s)" --json >/dev/null
VP=$(tools cloud_browser execute-js --lease-id "$L0" --script '(function(){var d=document,h=d.documentElement.innerHTML;var m=h.match(/EGX_VER=\x27([^\x27]+)\x27/);var c=d.querySelector("link[href*=app.css]");return JSON.stringify({egx:m?m[1]:"",css:c?((c.getAttribute("href")||"").split("v=")[1]||""):""});})()' --json | jq -r '.content // .result // .')
EGX=$(printf '%s' "$VP" | jq -r '.egx // empty')
CSS=$(printf '%s' "$VP" | jq -r '.css // empty')
tools cloud_browser report --lease-id "$L0" --website egxlens.github.io --outcome success --did found --json >/dev/null
tools cloud_browser_scheduler release --lease-id "$L0" --json >/dev/null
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

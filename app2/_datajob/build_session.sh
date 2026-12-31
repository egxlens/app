#!/usr/bin/env bash
# Build a session snapshot: scan the exchange, build snap.json, refuse to publish an empty one.
# Called by the daily workflow, and again by the publish-gate retry when the feed was still
# settling on the first pass (30 Dec: ten rows and GPPL landed minutes after the scan ran).
set -o pipefail
mkdir -p "$RUNNER_TEMP/out"
if ! EGX_OUT_DIR="$RUNNER_TEMP/out" python _datajob/scan_sniper.py 2>&1 | tee "$RUNNER_TEMP/scan.log"; then
  echo "--- scan tail ---"; tail -40 "$RUNNER_TEMP/scan.log"
  exit 1
fi
if [ ! -f "$RUNNER_TEMP/out/sniper.ts" ]; then
  echo "no new session from the scan (market closed) - nothing to publish"
  exit 0
fi
EGX_SNIPER_TS="$RUNNER_TEMP/out/sniper.ts" EGX_FORCE="${EGX_FORCE:-}" EGX_PA_BUILD=1 python _datajob/make_snap.py "$RUNNER_TEMP/snap.json"
python - <<'PY'
import json, os, sys
d = json.load(open(os.environ['RUNNER_TEMP'] + '/snap.json'))
# publish_plans empties SNIPER_PICKS on purpose: a snapshot is good when it
# carries this session's stamp, its plan set and its prices.
if not d.get('SNIPER_LAST_DATE') or not (d.get('PLANS') or {}).get('plans') or not d.get('EGX_SNAPSHOT_PRICES'):
    sys.exit('refusing to publish an empty snapshot')
print('ok gen', d['SNIPER_GEN'], 'session', d['SNIPER_LAST_DATE'],
      'plans', len((d.get('PLANS') or {}).get('plans') or {}),
      'prices', len(d['EGX_SNAPSHOT_PRICES']))
PY
python - <<'PY'
import json, os
new = json.load(open(os.environ['RUNNER_TEMP'] + '/snap.json'))
try:
    old = json.load(open('snap.json'))
except Exception:
    old = {}
nd = str(new.get('SNIPER_LAST_DATE') or '')[:10]
od = str(old.get('SNIPER_LAST_DATE') or '')[:10]
force = str(os.environ.get('EGX_FORCE', '')).lower() in ('1', 'true', 'yes')
if nd and od and nd <= od and not force:
    print('no newer session (%s <= %s) - nothing to publish' % (nd, od))
    open(os.environ['RUNNER_TEMP'] + '/skip', 'w').write('1')
else:
    print('new session', nd, 'over', od)
PY
if [ -f "$RUNNER_TEMP/skip" ]; then
  echo "snapshot unchanged - no commit"
  exit 0
fi
cp "$RUNNER_TEMP/snap.json" snap.json

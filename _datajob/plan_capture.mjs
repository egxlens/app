// ../_job/plan-job.ts
import fs from "fs";

// ../src/plan-core.ts
function buildLevels(bars, openNow, priceOverride, strictRes) {
  const n = bars.length;
  const base = openNow && n > 1 ? bars[n - 2] : bars[n - 1];
  const P = (base.h + base.l + base.c) / 3;
  const price = priceOverride ?? bars[n - 1].c;
  const raw = [
    { v: P + (base.h - base.l), tag: "r2", side: "res" },
    { v: 2 * P - base.l, tag: "r1", side: "res" },
    { v: 2 * P - base.h, tag: "s1", side: "sup" },
    { v: P - (base.h - base.l), tag: "s2", side: "sup" }
  ];
  const from = Math.max(2, n - 126);
  for (let i = from; i < n - 2; i++) {
    const h = bars[i].h, l = bars[i].l;
    if (h > bars[i - 1].h && h > bars[i - 2].h && h > bars[i + 1].h && h > bars[i + 2].h) raw.push({ v: h, tag: "hi", side: "res" });
    if (l < bars[i - 1].l && l < bars[i - 2].l && l < bars[i + 1].l && l < bars[i + 2].l) raw.push({ v: l, tag: "lo", side: "sup" });
  }
  const dedupe = (lv) => {
    const s = lv.slice().sort((a, b) => a.v - b.v);
    const out2 = [];
    for (const x of s) {
      const lastO = out2[out2.length - 1];
      if (!lastO || Math.abs(x.v - lastO.v) / price >= 0.012) out2.push(x);
    }
    return out2;
  };
  const above = dedupe(raw.filter((x) => x.side === "res" && (strictRes ? x.v > price : x.v >= price * 0.995))).slice(0, 3);
  const belowAll = dedupe(raw.filter((x) => x.side === "sup" && x.v < price * 0.995));
  const below = belowAll.slice(Math.max(0, belowAll.length - 3));
  return { price, above, below };
}
function planOf(bars, openNow, snapClose, horizon) {
  const n = bars.length;
  if (!n) return null;
  const last = bars[n - 1];
  const price = snapClose != null && Number.isFinite(snapClose) ? snapClose : last.c;
  const { above: aboveAll, below } = buildLevels(bars, openNow, price);
  const above = horizon === "spec" ? buildLevels(bars, openNow, price, true).above : aboveAll;
  if (!(below.length && above.length)) return null;
  const sup1 = below[below.length - 1];
  const sup2 = below.length > 1 ? below[below.length - 2] : null;
  const res1 = above[0], res2 = above.length > 1 ? above[1] : null, res3 = above.length > 2 ? above[2] : null;
  let entryLv = sup1, stopLv = sup1, t1Lv = res1;
  let t2 = res2 ? res2.v : null;
  if (horizon === "swing") {
    if (sup2) stopLv = sup2;
    t1Lv = res2 || res1;
    t2 = null;
  } else if (horizon === "inv") {
    if (sup2) {
      entryLv = sup2;
      stopLv = sup2;
    }
    t1Lv = res3 || res2 || res1;
    t2 = null;
  }
  const hasSnap = snapClose != null && Number.isFinite(snapClose);
  const specTick = price > 2 ? 0.01 : 1e-3;
  const entry = hasSnap ? horizon === "spec" ? Math.round((price - specTick) * 1e3) / 1e3 : price : entryLv.v;
  if (hasSnap) {
    stopLv = below[below.length - 1];
  }
  const stop = stopLv.v * 0.995;
  return [entry, stop, t1Lv.v, t2];
}

// ../_job/plan-job.ts
var r3 = (n) => n == null ? null : Math.round(n * 1e3) / 1e3;
var inp = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
var out = {};
var why = [];
for (const sym of Object.keys(inp)) {
  const { bars, snap } = inp[sym];
  try {
    const o = {};
    for (const h of ["spec", "swing", "inv"]) {
      const p = planOf(bars, false, snap, h);
      if (!p) continue;
      const entry = p[0], stop = p[1], t1 = p[2], t2raw = p[3];
      // A target at or below the entry is not a plan: the resistance it picked sits on
      // the price itself (a 1.02 stock whose nearest level is 1.02). Clamping it to one
      // tick above the entry would publish a reward the data does not support, so the
      // horizon is dropped and the reason logged instead.
      if (!(stop <= entry && entry < t1)) {
        why.push(sym + "." + h + " rejected: stop " + stop + " entry " + entry + " target1 " + t1);
        continue;
      }
      const t2 = t2raw != null && t2raw > t1 ? t2raw : null;
      if (t2raw != null && t2 === null) why.push(sym + "." + h + " target2 dropped: " + t2raw + " is not above target1 " + t1);
      o[h] = [entry, stop, t1, t2].map(r3);
    }
    if (Object.keys(o).length) out[sym] = o;
  } catch {
  }
}
if (why.length) console.log(why.join("\n"));
fs.writeFileSync(process.argv[3], JSON.stringify(out));
console.log("plans", Object.keys(out).length, "of", Object.keys(inp).length);

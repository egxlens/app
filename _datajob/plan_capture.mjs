// Stock-page plan, computed with the engine rule Ahmed agreed on (2026-12-10, option B):
//   * a plan exists only when the last session is a CONFIRMATION candle that follows a BREAKOUT
//     candle (breakout = close above the highest high of the previous 20 sessions);
//   * stop = lowest low of the last 5 sessions - 0.3 x ATR(14), and never closer than 1.5% to entry;
//   * target 1 = the 20-session high when it sits between +2% and +10% from entry, otherwise +5%,
//     and never more than +10%;
//   * target 2 = the nearest resistance above target 1, at least 2% beyond it, never above +10%
//     from the entry (there is no second-target rule in the course rulebook). None -> no target 2.
// Every symbol gets an answer: either a plan, or the reason there is no entry, so the page can say
// «لا يوجد دخول» instead of showing a plan the rule does not support.
import fs from "fs";

const LOOK = 20;   // breakout level: highest high of the previous 20 sessions
const WINDOW = 5;  // how far back the breakout candle may be
const ATR_N = 14;  // ATR window
const FLOOR = 0.015; // stop stays at least 1.5% away from entry
const T2_GAP = 0.02; // target 2 sits at least 2% above target 1
const CAP = 0.10;    // nothing above +10% from the entry

const r3 = (n) => (n == null ? null : Math.round(n * 1e3) / 1e3);

function atr(bars) {
  const n = bars.length;
  if (n < ATR_N + 1) return null;
  let s = 0;
  for (let j = n - ATR_N; j < n; j++) {
    const b = bars[j], p = bars[j - 1];
    s += Math.max(b.h - b.l, Math.abs(b.h - p.c), Math.abs(b.l - p.c));
  }
  return s / ATR_N;
}

function structure(bars) {
  const n = bars.length;
  const out = { breakout: null, broken_level: null, confirm: null, confirm_kind: null, confirm_is_last: false };
  if (n < LOOK + 3) return { ...out, note: "short" };
  let iBrk = null;
  let iNoOpen = null;   // a close above the level, but the session's open is missing or impossible
  for (let i = n - WINDOW; i < n; i++) {
    if (i < LOOK) continue;
    const lvl = Math.max(...bars.slice(i - LOOK, i).map((b) => b.h));
    const b = bars[i];
    if (!(b.c > lvl)) continue;
    const openOk = b.o > 0 && b.o >= b.l - 1e-9 && b.o <= b.h + 1e-9;
    if (!openOk) { iNoOpen = i; out.broken_level = lvl; continue; }
    if (b.c > b.o) {
      iBrk = i;
      out.breakout = i;
      out.broken_level = lvl;
    }
  }
  if (iBrk === null && iNoOpen !== null) return { ...out, note: "open_missing" };
  if (iBrk === null) return { ...out, note: "nobreak" };
  if (iBrk < n - 1) {
    const brk = bars[iBrk], nxt = bars[iBrk + 1];
    const strong = nxt.c > brk.h;
    const loose = nxt.c > brk.c;
    out.confirm = iBrk + 1;
    out.confirm_kind = strong ? "strong" : loose ? "loose" : null;
    out.confirm_is_last = iBrk + 1 === n - 1;
    if (out.confirm_kind === null) return { ...out, note: "noconfirm" };
    return { ...out, note: "ok" };
  }
  return { ...out, note: "noconfirm_yet" };
}

// Swing highs (a high above the two bars on each side) — the resistances target 2 may use.
function swingHighs(bars) {
  const n = bars.length, out = [];
  for (let i = Math.max(2, n - 126); i < n - 2; i++) {
    const h = bars[i].h;
    if (h > bars[i - 1].h && h > bars[i - 2].h && h > bars[i + 1].h && h > bars[i + 2].h) out.push(h);
  }
  return out;
}

// Returns { plan: [entry, stop, t1, t2] } or { none: "<reason for the customer>" }.
function enginePlan(bars, snapClose) {
  const n = bars.length;
  if (n < LOOK + ATR_N + 2) return { none: "تاريخ السهم قصير، مش كفاية لحساب خطة" };
  const st = structure(bars);
  if (st.note === "open_missing") return { none: "شمعة الاختراق فتحها مش متاح، فمش ممكن نتأكد إنها خضرا" };
  if (st.note === "nobreak") return { none: "مفيش اختراق في آخر ٥ جلسات" };
  if (st.note === "noconfirm_yet") return { none: "اختراق على آخر جلسة، ولسه مفيش شمعة تأكيد" };
  if (st.note === "noconfirm") return { none: "الاختراق من غير شمعة تأكيد" };
  if (!st.confirm_is_last) return { none: "الاختراق اتأكد قبل كده، ومستني اختراق جديد" };
  const a = atr(bars);
  if (!(a > 0)) return { none: "مفيش تقلب كفاية لحساب الوقف" };
  const entry = snapClose != null && Number.isFinite(snapClose) ? snapClose : bars[n - 1].c;
  if (!(entry > 0)) return { none: "مفيش سعر إغلاق صالح" };
  const lo5 = Math.min(...bars.slice(n - 5).map((b) => b.l));
  let stop = lo5 - 0.3 * a;
  const floor = entry * (1 - FLOOR);
  if (stop > floor) stop = floor; // never closer than 1.5% to the entry
  const hi20 = Math.max(...bars.slice(n - LOOK).map((b) => b.h));
  let t1 = hi20;
  if (!(t1 >= entry * 1.02 && t1 <= entry * (1 + CAP))) t1 = entry * 1.05;
  if (t1 > entry * (1 + CAP)) t1 = entry * (1 + CAP);
  if (!(stop < entry && entry < t1)) return { none: "الأرقام مش متماسكة، مفيش خطة" };
  let t2 = null;
  for (const h of swingHighs(bars)) {
    if (!(h >= t1 * (1 + T2_GAP))) continue;
    if (h > entry * (1 + CAP)) continue;
    if (t2 === null || h < t2) t2 = h;
  }
  return { plan: [r3(entry), r3(stop), r3(t1), t2 == null ? null : r3(t2)] };
}

// Nearest names to a breakout, for the «قائمة متابعة» list: same bars, same 20-session level.
// state "confirm" = closed above the level with a verified green candle on the last session and is
// only waiting for its confirmation candle; "wait" = still under the level it has to close above next.
function watchRow(bars) {
  const n = bars.length;
  if (n < LOOK + 3) return null;
  const b = bars[n - 1];
  const prevLevel = Math.max(...bars.slice(n - 1 - LOOK, n - 1).map((x) => x.h));
  const nextLevel = Math.max(...bars.slice(n - LOOK).map((x) => x.h));
  if (!(prevLevel > 0) || !(nextLevel > 0) || !(b.c > 0)) return null;
  const openOk = b.o > 0 && b.o >= b.l - 1e-9 && b.o <= b.h + 1e-9;
  if (b.c > prevLevel && openOk && b.c > b.o) {
    return { level: r3(prevLevel), close: r3(b.c), dist: Math.round((prevLevel / b.c - 1) * 1000) / 10, state: "confirm" };
  }
  return { level: r3(nextLevel), close: r3(b.c), dist: Math.round((nextLevel / b.c - 1) * 1000) / 10, state: "wait" };
}

const inp = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const plans = {};
const none = {};
const watch = [];
const why = [];
for (const sym of Object.keys(inp)) {
  const { bars, snap } = inp[sym] || {};
  try {
    if (!Array.isArray(bars) || !bars.length) {
      none[sym] = "بيانات السهم مش متاحة الجلسة دي";
      why.push(sym + " no bars");
      continue;
    }
    const wr = watchRow(bars);
    if (wr) watch.push(Object.assign({ sym: sym }, wr));
    const o = enginePlan(bars, snap);
    if (o.plan) plans[sym] = { spec: o.plan };
    else {
      none[sym] = o.none;
      why.push(sym + " none: " + o.none);
    }
  } catch (e) {
    none[sym] = "تعذّر حساب الخطة";
    why.push(sym + " error " + String(e).slice(0, 80));
  }
}
if (why.length) console.log(why.join("\n"));
watch.sort((a, b) => ((a.state === "confirm" ? 0 : 1) - (b.state === "confirm" ? 0 : 1))
  || Math.abs(a.dist) - Math.abs(b.dist) || (a.sym < b.sym ? -1 : 1));
fs.writeFileSync(process.argv[3], JSON.stringify({ plans, none, watch: watch.slice(0, 12) }));
console.log("plans", Object.keys(plans).length, "none", Object.keys(none).length, "of", Object.keys(inp).length);

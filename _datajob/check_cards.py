#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حارس الكروت قبل النشر: أي كارت (هدية أو غيره) بيعرض أرقام سهم لازم تكون نفس أرقام الخطة
اللي صفحة السهم بتقراها فعلًا — الدخول، نطاق الدخول، الوقف، الهدف الأول، والهدف التاني لو موجود.

بيشتغل جوّه verify_publish.py. لو مفيش كارت معلن، مبيعملش حاجة وبيعدّي.

الكارت بيعلن أرقامه في ملفه نفسه:
  window.__EGX_CARD_NUMBERS = { SYM: { entry, entryLow, entryHigh, stop, t1, t2 } }

والحارس بيحسب الخطة الفعلية بنفس كود التطبيق: بيقرا <script id="egx-plan-src"> من index.html،
بيحمّله على snap.json، وبعدين بيحمّل plan-override.js — يعني نفس اللي هيشوفه العميل بالحرف.

usage: check_cards.py <repo>
"""
import json, os, re, subprocess, sys

NODE_HARNESS = r"""
const fs = require('fs');
const root = process.argv[2];
const syms = JSON.parse(process.argv[3]);

global.window = {};
global.document = { readyState: 'complete', querySelector: () => null, addEventListener: () => {}, body: {} };
global.MutationObserver = function () { this.observe = function () {}; };
global.setInterval = () => 0;

const html = fs.readFileSync(root + '/index.html', 'utf8');
const m = html.match(/<script id="egx-plan-src">([\s\S]*?)<\/script>/);
if (!m) { console.error('NO_PLAN_SRC'); process.exit(2); }
const snap = JSON.parse(fs.readFileSync(root + '/snap.json', 'utf8'));
window.__EGX_SNAPD = snap;
try { eval(m[1]); } catch (e) { console.error('PLAN_EVAL ' + e.message); process.exit(2); }
const ovrPath = root + '/plan-override.js';
if (fs.existsSync(ovrPath)) {
  try { eval(fs.readFileSync(ovrPath, 'utf8')); } catch (e) { console.error('OVR_EVAL ' + e.message); process.exit(2); }
}
const out = {};
for (const s of syms) { try { out[s] = window.__egxPlan(s); } catch (e) { out[s] = null; } }
process.stdout.write(JSON.stringify(out));
"""

TOL = 0.005


def declared_cards(root):
    """كل كارت معلن أرقامه في أي ملف .js في جذر الموقع."""
    found = []
    for fn in sorted(os.listdir(root)):
        if not fn.endswith('.js'):
            continue
        path = os.path.join(root, fn)
        try:
            src = open(path, encoding='utf-8').read()
        except Exception:
            continue
        for m in re.finditer(r'window\.__EGX_CARD_NUMBERS\s*=\s*(\{.*?\})\s*;', src, re.S):
            try:
                obj = json.loads(m.group(1))
            except Exception:
                found.append((fn, None))
                continue
            found.append((fn, obj))
    return found


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    cards = declared_cards(root)
    if not cards:
        print('CARDS OK: مفيش كارت معلن أرقامه، مفيش حاجة تتقارن.')
        return 0

    bad_decl, table = [], {}
    for fn, obj in cards:
        if obj is None:
            bad_decl.append(fn)
            continue
        for sym, nums in obj.items():
            table.setdefault(sym, []).append((fn, nums))
    if bad_decl:
        print('CARDS FAILED: إعلان أرقام الكارت مش JSON سليم في: ' + ', '.join(bad_decl))
        return 1

    harness = os.path.join(root, '_datajob', '_plan_harness.js')
    open(harness, 'w', encoding='utf-8').write(NODE_HARNESS)
    try:
        proc = subprocess.run(['node', harness, root, json.dumps(sorted(table.keys()))],
                              capture_output=True, text=True, timeout=180)
    finally:
        try:
            os.remove(harness)
        except Exception:
            pass
    if proc.returncode != 0:
        print('CARDS FAILED: مقدرتش أحسب الخطة الفعلية — ' + (proc.stderr or '').strip()[:300])
        return 1
    try:
        plans = json.loads(proc.stdout)
    except Exception:
        print('CARDS FAILED: مخرج حساب الخطة مش JSON.')
        return 1

    problems = []
    for sym, entries in sorted(table.items()):
        plan = plans.get(sym)
        if not plan or plan.get('state') not in ('available', 'waiting'):
            problems.append('%s: الكارت بيعرض أرقام والسهم مالوش خطة فعّالة في صفحة السهم (%s)'
                            % (sym, (plan or {}).get('state', 'null')))
            continue
        checks = [('entry', 'الدخول', plan.get('entry')),
                  ('stop', 'الوقف', plan.get('stop')),
                  ('t1', 'الهدف الأول', plan.get('t1'))]
        for fn, nums in entries:
            for key, label, plan_val in checks:
                if nums.get(key) is None:
                    continue
                if plan_val is None:
                    problems.append('%s (%s): الكارت بيقول %s %s وصفحة السهم مش بتعرضه'
                                    % (sym, fn, label, nums.get(key)))
                elif abs(float(nums[key]) - float(plan_val)) > TOL:
                    problems.append('%s (%s): %s في الكارت %s وفي صفحة السهم %s'
                                    % (sym, fn, label, nums[key], round(float(plan_val), 2)))
            if nums.get('entryLow') is not None and plan.get('zoneLo') is not None:
                if abs(float(nums['entryLow']) - float(plan['zoneLo'])) > TOL:
                    problems.append('%s (%s): أول نطاق الدخول في الكارت %s وفي صفحة السهم %s'
                                    % (sym, fn, nums['entryLow'], round(float(plan['zoneLo']), 2)))
            if nums.get('entryHigh') is not None and plan.get('zoneHi') is not None:
                if abs(float(nums['entryHigh']) - float(plan['zoneHi'])) > TOL:
                    problems.append('%s (%s): آخر نطاق الدخول في الكارت %s وفي صفحة السهم %s'
                                    % (sym, fn, nums['entryHigh'], round(float(plan['zoneHi']), 2)))
            if nums.get('t2') is not None:
                if plan.get('t2') is None:
                    problems.append('%s (%s): الكارت بيقول هدف تاني %s وصفحة السهم مش بتعرضه'
                                    % (sym, fn, nums['t2']))
                elif abs(float(nums['t2']) - float(plan['t2'])) > TOL:
                    problems.append('%s (%s): الهدف التاني في الكارت %s وفي صفحة السهم %s'
                                    % (sym, fn, nums['t2'], round(float(plan['t2']), 2)))
            if nums.get('t2lo') is not None and plan.get('t2') is not None:
                if float(nums['t2lo']) > float(plan['t2']) + TOL:
                    problems.append('%s (%s): أول الهدف التاني %s أعلى من هدف الصفحة %s'
                                    % (sym, fn, nums['t2lo'], round(float(plan['t2']), 2)))

    if problems:
        print('CARDS FAILED: %d فرق بين كارت وصفحة السهم' % len(problems))
        for p in problems:
            print('  - ' + p)
        return 1
    print('CARDS OK: %d سهم في الكروت مطابقين لأرقام صفحة السهم.' % len(table))
    return 0


if __name__ == '__main__':
    sys.exit(main())

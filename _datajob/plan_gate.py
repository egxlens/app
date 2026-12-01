"""Fail-closed gate for freezing/rotating plans. Returns (ok, reason). Any uncertainty -> not ok (baseline stays untouched)."""
import datetime, json, os

def plan_gate(sd8, hm, rows_on_date, rows_total, verified_dates, auto=None):
    try:
        d = datetime.date(int(sd8[:4]), int(sd8[4:6]), int(sd8[6:8]))
    except Exception:
        return False, 'bad session date'
    if d.weekday() in (4, 5):  # Friday, Saturday: no EGX session
        return False, 'not a trading weekday'
    if not (hm.isdigit() and len(hm) == 4 and hm >= '1430'):
        return False, 'written before the 14:30 close'
    if rows_total < 150 or rows_on_date < 0.6 * rows_total:
        return False, 'snapshot rows too few or mixed dates'
    # Automatic confirmation (official feed): market reported Closed, the session is not in the future, and its close time has passed.
    # auto = dict(closed=bool, now=datetime in Cairo, prev_close_match=float 0..1 or None, rows_after_close=float 0..1)
    if sd8 in verified_dates:
        return True, 'ok (listed)'
    if not auto:
        return False, 'no official confirmation'
    now = auto.get('now')
    if not auto.get('closed'):
        return False, 'official status is not Closed'
    if now is None or d > now.date() or (d == now.date() and now.strftime('%H%M') < '1430'):
        return False, 'session not over yet'
    if auto.get('rows_after_close', 0) < 0.8:
        return False, 'too many rows written before the close'
    pm = auto.get('prev_close_match')
    if pm is not None and pm < 0.85:
        return False, 'previous-close continuity check failed'
    return True, 'ok (official feed)'

def load_verified(path):
    try:
        return set(json.load(open(path)))
    except Exception:
        return set()

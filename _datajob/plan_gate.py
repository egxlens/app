"""Fail-closed gate for freezing/rotating plans. Returns (ok, reason). Any uncertainty -> not ok (baseline stays untouched)."""
import datetime, json, os

def plan_gate(sd8, hm, rows_on_date, rows_total, verified_dates):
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
    if sd8 not in verified_dates:
        return False, 'session not confirmed complete against an official source'
    return True, 'ok'

def load_verified(path):
    try:
        return set(json.load(open(path)))
    except Exception:
        return set()

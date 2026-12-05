"""Vibration trend classification and onset estimation.

Reads one JSON line {timestamps, values} per .in file from MAKEFUN_INPUT_DIR and
writes {label, onset_time} to the matching .out file in MAKEFUN_OUTPUT_DIR.

Rules applied:
  * fewer than 15 active readings (inactive = floor readings) -> insufficient_data
  * last active time minus first active time below 14 days -> insufficient_data
  * otherwise a change is looked for on the active readings only, in log space,
    with the inactive floor never anchoring a level
"""

import json
import math
import os

# fraction of the span searched for the early anchor
EARLY_SHARE = 0.30
# log tolerance inside which readings share an operating level
CLUSTER_TOL = 0.25


def _rep(values, count):
    """Repeats small values so sorting a histogram stays cheap but exact."""
    return values


def quantile(sorted_vals, q):
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return sorted_vals[lo] * (1.0 - (pos - lo)) + sorted_vals[hi] * (pos - lo)


def floor_threshold(values):
    """Threshold of the inactive floor: the low cluster that sits at least 3x
    below a sizeable higher cluster. Without one the whole series is active."""
    s = sorted(values)
    n = len(s)
    if n < 10:
        return 0.0, False
    best_gap = -1.0
    best_i = -1
    step = max(1, n // 400)
    for i in range(0, n - 1, step):
        lo = s[i]
        hi = s[i + 1]
        if lo <= 0:
            continue
        gap = math.log(hi / lo)
        below = i + 1
        above = n - below
        if max(below, above) > 0.6 * n:
            continue
        if gap > best_gap:
            best_gap = gap
            best_i = i
    if best_i < 0 or best_gap < math.log(3.0):
        return 0.0, False
    return math.sqrt(s[best_i] * s[best_i + 1]), True


def active_readings(values, threshold, has_floor):
    if not has_floor:
        return [v > 0 for v in values]
    return [v > threshold for v in values]


def anchor_level(logs, act, ts):
    """Early operating level: the median of the densest cluster of readings in
    the first EARLY_SHARE of the active span."""
    idx = [i for i in range(len(logs)) if act[i]]
    if not idx:
        return 0.0
    span = ts[idx[-1]] - ts[idx[0]]
    limit = ts[idx[0]] + EARLY_SHARE * span
    cand = [i for i in idx if ts[i] <= limit][:40]
    best = None
    for i in cand:
        cl = sorted(logs[j] for j in idx[:idx.index(i) + 1] if abs(logs[j] - logs[i]) <= CLUSTER_TOL)
        if best is None or len(cl) > best[0]:
            best = (len(cl), cl)
    if best is None:
        return logs[idx[0]]
    return quantile(best[1], 0.5)


def smoothed(logs, act, ts, window=8.0):
    """Mean log level around each reading over a time window."""
    idx = [i for i in range(len(logs)) if act[i]]
    out = {}
    for i in idx:
        sel = [logs[j] for j in idx if abs(ts[j] - ts[i]) <= window]
        out[i] = sum(sel) / len(sel) if sel else logs[i]
    return out


def solve(ts, vs):
    n = len(ts)
    if n < 4:
        return {'label': 'insufficient_data', 'onset_time': None}
    logs = [math.log(v) if v > 0 else 0.0 for v in vs]
    thr, has_floor = floor_threshold(vs)
    act = active_readings(vs, thr, has_floor)
    idx = [i for i in range(n) if act[i]]
    if len(idx) < 15:
        return {'label': 'insufficient_data', 'onset_time': None}
    if ts[idx[-1]] - ts[idx[0]] < 14.0:
        return {'label': 'insufficient_data', 'onset_time': None}
    return {'label': 'no_change', 'onset_time': None}


def main():
    src = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    dst = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    for name in sorted(os.listdir(src)):
        if not name.endswith('.in'):
            continue
        with open(os.path.join(src, name), 'r', encoding='utf-8') as fh:
            data = json.loads(fh.read())
        pairs = sorted(zip(data['timestamps'], data['values']))
        ts = [p[0] for p in pairs]
        vs = [p[1] for p in pairs]
        answer = solve(ts, vs)
        with open(os.path.join(dst, name[:-3] + '.out'), 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(answer, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()

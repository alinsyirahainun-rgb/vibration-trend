# vibration-trend

Entry for the make.fun bounty "Vibration Trend Classification and Onset Estimation".

The program (`main.py`, Python 3.13 standard library only) reads one JSON line per
case from `MAKEFUN_INPUT_DIR` and writes `{label, onset_time}` to `MAKEFUN_OUTPUT_DIR`.

What it does today:

- Splits the series into an inactive floor and active readings, using the largest
  well-separated gap in the sorted values (no split when every reading shares a
  level, so a steady series is never mistaken for one with a floor).
- Applies the rules that need no change model: fewer than 15 active readings, or
  less than 14 days between the first and the last active reading, is
  `insufficient_data`.
- Builds the early operating level from the densest cluster of readings at the
  start of the active span, in log space, so a slow climb is measured from where
  the baseline really was.

The remaining work is the change model itself: separating a small persistent
step from slow drift and from a spike that recovers, with the onset at the first
reading that leaves the earlier level.

License: MIT.

import math

def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError('intervals must be a list or tuple')
    cleaned = []
    for item in intervals:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError('each interval must be a list or tuple of length 2')
        start, end = item[0], item[1]
        for v in (start, end):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError('endpoints must be int or float')
            if isinstance(v, float) and not math.isfinite(v):
                raise ValueError('endpoints must be finite')
        if start > end:
            raise ValueError('start must not exceed end')
        if start == end:
            continue
        cleaned.append([start, end])
    cleaned.sort(key=lambda x: (x[0], x[1]))
    merged = []
    for s, e in cleaned:
        if merged and s < merged[-1][1]:
            if e > merged[-1][1]:
                merged[-1][1] = e
        else:
            merged.append([s, e])
    return merged

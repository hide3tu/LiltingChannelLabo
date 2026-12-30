def merge_intervals(intervals):
    import math

    if not isinstance(intervals, (list, tuple)):
        raise ValueError('intervals must be a list or tuple')

    valid = []
    for interval in intervals:
        if not isinstance(interval, (list, tuple)) or len(interval) != 2:
            raise ValueError('each interval must be a list or tuple of length 2')
        start, end = interval
        for endpoint in (start, end):
            if isinstance(endpoint, bool) or not isinstance(endpoint, (int, float)):
                raise ValueError('endpoints must be int or float, excluding bool')
            if isinstance(endpoint, float) and not math.isfinite(endpoint):
                raise ValueError('endpoints must be finite')
        if start > end:
            raise ValueError('start must not exceed end')
        if start < end:
            valid.append((start, end))

    valid.sort(key=lambda interval: interval[0])
    merged = []
    for start, end in valid:
        if merged and start < merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged

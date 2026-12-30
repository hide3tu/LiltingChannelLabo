def merge_intervals(intervals):
    import math

    if not isinstance(intervals, (list, tuple)):
        raise ValueError("intervals must be a list or tuple")

    cleaned = []
    for item in intervals:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("each interval must be a list or tuple of length 2")
        start, end = item
        for value in (start, end):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("endpoints must be int or float and not bool")
            if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                raise ValueError("endpoints must be finite")
        if start > end:
            raise ValueError("start must be <= end")
        if start == end:
            continue
        cleaned.append([start, end])

    cleaned.sort(key=lambda x: x[0])
    merged = []
    for start, end in cleaned:
        if not merged or start >= merged[-1][1]:
            merged.append([start, end])
        else:
            if end > merged[-1][1]:
                merged[-1][1] = end
    return merged
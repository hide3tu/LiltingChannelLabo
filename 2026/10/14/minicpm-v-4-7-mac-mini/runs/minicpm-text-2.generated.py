import math

def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError("intervals must be a list or tuple")
    
    processed = []
    for item in intervals:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("Each interval must be a list or tuple of length 2")
        start, end = item
        
        if isinstance(start, bool) or isinstance(end, bool):
            raise ValueError("Boolean values are not allowed for endpoints")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            raise ValueError("Endpoints must be int or float")
        if math.isnan(start) or math.isnan(end):
            raise ValueError("NaN values are not allowed")
        if math.isinf(start) or math.isinf(end):
            raise ValueError("Infinite values are not allowed")
        if start > end:
            raise ValueError("start must not be greater than end")
        
        if start == end:
            continue
            
        processed.append((start, end))
    
    if not processed:
        return []
    
    processed.sort(key=lambda x: x[0])
    
    merged = []
    current_start, current_end = processed[0]
    
    for start, end in processed[1:]:
        if start < current_end:  # Overlap: start < end of current interval
            current_end = max(current_end, end)
        else:
            merged.append([current_start, current_end])
            current_start, current_end = start, end
    
    merged.append([current_start, current_end])
    return merged
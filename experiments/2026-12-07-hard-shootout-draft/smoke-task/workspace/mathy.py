def clamp(x, lo, hi):
    """Return x limited to the closed range [lo, hi]."""
    if x < lo:
        return hi
    if x > hi:
        return lo
    return x

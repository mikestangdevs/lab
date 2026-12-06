import time


class TTLCache:
    """A fixed-size LRU cache whose entries expire after `ttl` seconds."""

    def __init__(self, capacity, ttl, clock=time.monotonic):
        raise NotImplementedError

    def get(self, key, default=None):
        raise NotImplementedError

    def put(self, key, value):
        raise NotImplementedError

    def __len__(self):
        raise NotImplementedError

    def __contains__(self, key):
        raise NotImplementedError

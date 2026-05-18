"""Simple caching decorator"""

from __future__ import annotations

import functools
import time
from typing import Any


_cache_store: dict[str, tuple[float, Any]] = {}


def cache(ttl: int = 300):
    """Simple in-memory cache decorator with TTL (seconds)"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Build cache key from function name + args
            key_parts = [func.__qualname__]
            key_parts.extend(str(a) for a in args[1:])  # Skip self
            key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
            cache_key = "|".join(key_parts)

            # Check cache
            if cache_key in _cache_store:
                expire_at, value = _cache_store[cache_key]
                if time.time() < expire_at:
                    return value

            # Execute and cache
            result = func(*args, **kwargs)
            _cache_store[cache_key] = (time.time() + ttl, result)
            return result
        return wrapper
    return decorator


def clear_cache():
    """Clear all cached entries"""
    _cache_store.clear()

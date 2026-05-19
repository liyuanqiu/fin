"""Shared file-system cache for `fin` data scripts.

Cache layout:
    .cache/<source>/<sha1-of-key>.json
    .cache/<source>/<sha1-of-key>.meta.json   # written-at, ttl, original_key

Usage:
    from cache import cache_get, cache_put, cached

    # Manual:
    hit = cache_get("edgar", key, ttl_seconds=None)  # None = forever
    if hit is None:
        data = fetch_from_network()
        cache_put("edgar", key, data)

    # Decorator:
    @cached("yfin", ttl_seconds=86400)
    def get_history(ticker, period):
        ...

Cache TTL guidance (codify per-source in callers, NOT here):
    SEC filings / XBRL          : ttl=None (immutable, cache forever)
    Fundamentals from XBRL      : ttl=None until next earnings; caller invalidates
    FRED macro time series      : ttl=86400 (1 day)
    News / transcripts / IR     : ttl=604800 (7 days)
    Realtime quotes / options   : DO NOT CACHE (or ttl<=60)
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Optional

CACHE_ROOT = Path(__file__).resolve().parent.parent / ".cache"


def _key_hash(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def _paths(source: str, key: str) -> tuple[Path, Path]:
    h = _key_hash(key)
    base = CACHE_ROOT / source
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{h}.json", base / f"{h}.meta.json"


def cache_get(source: str, key: str, ttl_seconds: Optional[int] = None) -> Optional[Any]:
    """Return cached value or None on miss / expiry.

    ttl_seconds=None means "never expire" (default for immutable data like
    SEC filings). Set ttl explicitly for time-bounded data.
    """
    data_path, meta_path = _paths(source, key)
    if not data_path.exists() or not meta_path.exists():
        return None
    try:
        meta = json.loads(meta_path.read_text())
    except (json.JSONDecodeError, OSError):
        return None

    if ttl_seconds is not None:
        age = time.time() - meta.get("written_at", 0)
        if age > ttl_seconds:
            return None

    try:
        return json.loads(data_path.read_text())
    except (json.JSONDecodeError, OSError):
        return None


def cache_put(source: str, key: str, value: Any) -> None:
    data_path, meta_path = _paths(source, key)
    data_path.write_text(json.dumps(value, default=str))
    meta_path.write_text(json.dumps({
        "written_at": time.time(),
        "original_key": key,
    }))


def cached(source: str, ttl_seconds: Optional[int] = None) -> Callable:
    """Decorator that keys the cache off the function name + args."""
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = f"{fn.__name__}:{json.dumps([args, kwargs], default=str, sort_keys=True)}"
            hit = cache_get(source, key, ttl_seconds=ttl_seconds)
            if hit is not None:
                return hit
            value = fn(*args, **kwargs)
            cache_put(source, key, value)
            return value
        return wrapper
    return decorator


def cache_invalidate(source: str, key: str) -> bool:
    """Drop a specific entry. Returns True if something was deleted."""
    data_path, meta_path = _paths(source, key)
    removed = False
    for p in (data_path, meta_path):
        if p.exists():
            p.unlink()
            removed = True
    return removed


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("usage: cache.py <stats|clear> [source]", file=sys.stderr)
        sys.exit(2)
    cmd = sys.argv[1]
    if cmd == "stats":
        if not CACHE_ROOT.exists():
            print("(empty)")
            sys.exit(0)
        for src_dir in sorted(CACHE_ROOT.iterdir()):
            if not src_dir.is_dir():
                continue
            entries = list(src_dir.glob("*.json"))
            data = [e for e in entries if not e.name.endswith(".meta.json")]
            size = sum(e.stat().st_size for e in entries)
            print(f"{src_dir.name:20s} {len(data):6d} entries  {size/1024:8.1f} KB")
    elif cmd == "clear":
        src = sys.argv[2] if len(sys.argv) > 2 else None
        target = CACHE_ROOT / src if src else CACHE_ROOT
        if target.exists():
            import shutil
            shutil.rmtree(target)
            print(f"cleared {target}")
        else:
            print(f"nothing at {target}")
    else:
        print(f"unknown command: {cmd}", file=sys.stderr)
        sys.exit(2)

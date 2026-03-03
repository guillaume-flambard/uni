"""
Advanced YOLO Features for UNI

Performance monitoring, caching, and optimization.
"""

import functools
import time
from typing import Any, Callable, Dict, Optional
import hashlib


class PerformanceMonitor:
    """Monitor function performance"""

    def __init__(self):
        self.stats: Dict[str, Dict[str, Any]] = {}

    def track(self, func: Callable) -> Callable:
        """Decorator to track function performance"""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            func_name = func.__name__

            try:
                result = func(*args, **kwargs)
                success = True
                error = None
            except Exception as e:
                result = None
                success = False
                error = str(e)
                raise
            finally:
                elapsed = (time.time() - start) * 1000

                if func_name not in self.stats:
                    self.stats[func_name] = {
                        "calls": 0,
                        "total_time_ms": 0,
                        "min_time_ms": float("inf"),
                        "max_time_ms": 0,
                        "success": 0,
                        "failures": 0,
                    }

                stats = self.stats[func_name]
                stats["calls"] += 1
                stats["total_time_ms"] += elapsed
                stats["min_time_ms"] = min(stats["min_time_ms"], elapsed)
                stats["max_time_ms"] = max(stats["max_time_ms"], elapsed)

                if success:
                    stats["success"] += 1
                else:
                    stats["failures"] += 1

            return result

        return wrapper

    def get_report(self) -> Dict[str, Any]:
        """Get performance report"""
        report = {}
        for func_name, stats in self.stats.items():
            calls = stats["calls"]
            report[func_name] = {
                "calls": calls,
                "avg_time_ms": stats["total_time_ms"] / calls if calls > 0 else 0,
                "min_time_ms": stats["min_time_ms"]
                if stats["min_time_ms"] != float("inf")
                else 0,
                "max_time_ms": stats["max_time_ms"],
                "success_rate": stats["success"] / calls if calls > 0 else 0,
            }
        return report


class SimpleCache:
    """Simple in-memory cache with TTL"""

    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl

    def _make_key(self, *args, **kwargs) -> str:
        """Create cache key from arguments"""
        key_data = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() < entry["expires"]:
                return entry["value"]
            else:
                del self.cache[key]
        return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache"""
        ttl = ttl or self.default_ttl
        self.cache[key] = {
            "value": value,
            "expires": time.time() + ttl,
        }

    def cached(self, ttl: Optional[int] = None):
        """Decorator for caching function results"""

        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                key = self._make_key(func.__name__, *args, **kwargs)
                cached_value = self.get(key)

                if cached_value is not None:
                    return cached_value

                result = func(*args, **kwargs)
                self.set(key, result, ttl)
                return result

            return wrapper

        return decorator

    def clear(self):
        """Clear all cache entries"""
        self.cache.clear()

    def stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        total = len(self.cache)
        expired = sum(
            1 for entry in self.cache.values() if time.time() > entry["expires"]
        )
        return {
            "total_entries": total,
            "expired_entries": expired,
            "active_entries": total - expired,
        }


# Global instances
monitor = PerformanceMonitor()
cache = SimpleCache()


# Example usage
if __name__ == "__main__":
    print("🚀 YOLO Advanced Features Demo\n")

    # Performance monitoring example
    @monitor.track
    def slow_function(n: int):
        time.sleep(0.1)
        return n * 2

    print("Testing performance monitor...")
    for i in range(5):
        slow_function(i)

    print(f"\n📊 Performance Report:")
    for func_name, stats in monitor.get_report().items():
        print(f"  {func_name}:")
        print(f"    Calls: {stats['calls']}")
        print(f"    Avg: {stats['avg_time_ms']:.2f}ms")
        print(f"    Success rate: {stats['success_rate']:.1%}")

    # Caching example
    @cache.cached(ttl=2)
    def expensive_calculation(x: int):
        time.sleep(0.5)
        return x**2

    print(f"\n💾 Cache Demo:")
    start = time.time()
    result1 = expensive_calculation(5)
    time1 = time.time() - start

    start = time.time()
    result2 = expensive_calculation(5)  # Should be cached
    time2 = time.time() - start

    print(f"  First call: {time1:.3f}s (result: {result1})")
    print(f"  Cached call: {time2:.3f}s (result: {result2})")
    print(f"  Speedup: {time1 / time2:.1f}x")
    print(f"  Cache stats: {cache.stats()}")

from collections import Counter, deque
from threading import Lock
import math

class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.counts = Counter()
        self.latencies = deque(maxlen=1000)
        self.errors = Counter()
        self.success_latencies = deque(maxlen=1000)
        self.rejected_latencies = deque(maxlen=1000)
        self.slow = 0
        self.total_seconds = 0.0
    def record(self, status, seconds, slow=0, error=None):
        with self.lock:
            self.counts[str(status)] += 1
            self.latencies.append(seconds)
            if 200 <= status < 300: self.success_latencies.append(seconds)
            if status == 429: self.rejected_latencies.append(seconds)
            self.total_seconds += seconds
            self.slow += slow
            if error:
                self.errors[error] += 1
    def snapshot(self):
        with self.lock:
            values = sorted(self.latencies)
            def summary(samples):
                ordered = sorted(samples)
                return {"sample_size": len(ordered), "mean_ms": round(sum(ordered)/len(ordered)*1000, 3) if ordered else 0, "p95_ms": round(ordered[math.ceil(len(ordered)*.95)-1]*1000, 3) if ordered else 0}
            return dict(success_latency=summary(self.success_latencies), rejected_latency=summary(self.rejected_latencies), requests=sum(self.counts.values()), statuses=dict(self.counts), errors=dict(self.errors), slow_queries=self.slow, latency_sum=self.total_seconds, p95_ms=round(values[math.ceil(len(values)*.95)-1]*1000,2) if values else 0, sample_size=len(values))
metrics = Metrics()

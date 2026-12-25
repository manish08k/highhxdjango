import unittest
from highhxdjango.core import Metrics
class MetricsTests(unittest.TestCase):
    def test_empty(self): self.assertEqual(Metrics().snapshot()['requests'],0)
    def test_record(self):
        m=Metrics(); m.record(500,.1,2,'ValueError'); s=m.snapshot(); self.assertEqual(s['errors'],{'ValueError':1}); self.assertEqual(s['slow_queries'],2); self.assertEqual(s['p95_ms'],100)
    def test_bounded(self):
        m=Metrics()
        for _ in range(1200): m.record(200,.01)
        self.assertEqual(m.snapshot()['sample_size'],1000); self.assertEqual(m.snapshot()['requests'],1200)
    def test_separate_latency(self):
        m=Metrics(); m.record(200,.1); m.record(429,.001)
        s=m.snapshot(); self.assertEqual(s['success_latency']['mean_ms'],100); self.assertEqual(s['rejected_latency']['mean_ms'],1)

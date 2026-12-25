from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
class IntegrationTests(TestCase):
    def setUp(self): cache.clear()
    def test_headers(self):
        r=self.client.get('/'); self.assertEqual(r.status_code,200); self.assertIn('X-Request-ID',r)
    @override_settings(HIGHHXDJANGO={'RATE_LIMIT':1})
    def test_rate_limit(self):
        self.assertEqual(self.client.get('/').status_code,200); self.assertEqual(self.client.get('/').status_code,429)
    def test_protected(self): self.assertEqual(self.client.get('/insights/stats/').status_code,302)
    def test_staff(self):
        self.client.force_login(get_user_model().objects.create_user(username='staff',is_staff=True))
        for path in ('','stats/','health/','metrics/'):
            self.assertEqual(self.client.get('/insights/'+path).status_code,200)
    @override_settings(HIGHHXDJANGO={'RATE_LIMIT':1,'RATE_PATH_LIMITS':{'/admin/':10}})
    def test_admin_separate_bucket(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(self.client.get('/').status_code,429)
        self.assertEqual(self.client.get('/admin/login/').status_code,200)
    @override_settings(HIGHHXDJANGO={'RATE_LIMIT':0})
    def test_unlimited(self):
        for _ in range(150): self.assertEqual(self.client.get('/').status_code,200)
    @override_settings(HIGHHXDJANGO={'RATE_LIMIT':1})
    def test_retry_after(self):
        self.client.get('/')
        r=self.client.get('/')
        self.assertEqual(r.status_code,429)
        self.assertGreater(int(r['Retry-After']),0)

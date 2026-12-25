import time
from django.core.management.base import BaseCommand
from highhxdjango.telemetry import sample_system
class Command(BaseCommand):
    help='Collect historical infrastructure metrics; run one sampler per host.'
    def handle(self,*args,**kwargs):
        while True:
            sample_system(); time.sleep(5)

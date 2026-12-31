from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth import get_user_model
from core.ml import fit
from core.models import TrainingRun
import json
class Command(BaseCommand):
    help='Train and evaluate models for a local analyst account.'
    def add_arguments(self,p):p.add_argument('username')
    def handle(self,*args,**options):
        user=get_user_model().objects.filter(username=options['username']).first()
        if user is None:raise CommandError('Create user first.')
        metrics,path=fit(user.id)
        TrainingRun.objects.create(owner=user,metrics=metrics,artifact=path)
        self.stdout.write(json.dumps(metrics,indent=2))

from django.db import models
from django.conf import settings
class Incident(models.Model):
    owner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    occurred_at=models.DateTimeField()
    source=models.CharField(max_length=30)
    host=models.CharField(max_length=100)
    message=models.TextField()
    features=models.JSONField()
    predicted=models.CharField(max_length=16)
    score=models.FloatField()
    classification_probability=models.FloatField()
    cluster=models.IntegerField(default=-1)
    explanation=models.JSONField(default=list)
    status=models.CharField(max_length=16,default='unreviewed')
    analyst_label=models.IntegerField(null=True,blank=True)
    notes=models.TextField(blank=True)
    created=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['-occurred_at','-id']
        indexes=[models.Index(fields=['owner','status']),models.Index(fields=['owner','predicted'])]
class TrainingRun(models.Model):
    owner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    created=models.DateTimeField(auto_now_add=True)
    metrics=models.JSONField()
    feedback_count=models.PositiveIntegerField(default=0)
    artifact=models.CharField(max_length=200)

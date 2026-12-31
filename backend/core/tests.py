from django.test import TestCase,Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from pathlib import Path
from tempfile import TemporaryDirectory
from django.contrib.auth import get_user_model
from . import ml
from .models import Incident
import json
class Workflow(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass();cls.tmp=TemporaryDirectory();cls.old=ml.ART;ml.ART=Path(cls.tmp.name)
    @classmethod
    def tearDownClass(cls):
        ml.ART=cls.old;cls.tmp.cleanup();super().tearDownClass()
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='analyst',password='testing-only-password')
        self.other=get_user_model().objects.create_user(username='other',password='testing-only-password')
        self.c=Client(enforce_csrf_checks=True)
    def post(self,p,data):
        return self.c.post(p,data=json.dumps(data),content_type='application/json',HTTP_X_CSRFTOKEN=self.c.cookies['csrftoken'].value)
    def test_complete_workflow(self):
        self.assertEqual(self.c.get('/api/dashboard/').status_code,403)
        self.c.get('/api/session/')
        self.assertEqual(self.c.post('/api/login/',data='{}',content_type='application/json').status_code,403)
        self.assertEqual(self.post('/api/login/',{'username':'analyst','password':'testing-only-password'}).status_code,200)
        r=self.post('/api/demo/',{});self.assertEqual(r.status_code,201,r.content);self.assertEqual(r.json()['imported'],160)
        d=self.c.get('/api/dashboard/').json();self.assertEqual(d['total'],160);self.assertGreater(d['alerts'],0)
        self.assertEqual(self.post('/api/demo/',{}).status_code,409)
        ix=Incident.objects.filter(owner=self.user).first();iy=Incident.objects.filter(owner=self.user).exclude(id=ix.id).first()
        self.assertEqual(self.post(f'/api/incidents/{ix.id}/feedback/',{'label':1,'notes':'Verified test case'}).status_code,200)
        det=self.c.get(f'/api/incidents/{iy.id}/').json();self.assertEqual(det['similar'][0]['id'],ix.id)
        r=self.post('/api/train/',{'use_feedback':True});self.assertEqual(r.status_code,200,r.content);self.assertEqual(r.json()['feedback_used'],1)
        self.assertEqual(r.json()['metrics']['test_rows'],800)
        self.assertIn(b'Verified test case',self.c.get('/api/report/').content)
        bad=self.c.post('/api/ingest/',{'file':SimpleUploadedFile('bad.csv',b'a,b\n1,2')},HTTP_X_CSRFTOKEN=self.c.cookies['csrftoken'].value)
        self.assertEqual(bad.status_code,400)
        csv=(ml.DATA/'demo.csv').read_bytes();good=self.c.post('/api/ingest/',{'file':SimpleUploadedFile('good.csv',csv)},HTTP_X_CSRFTOKEN=self.c.cookies['csrftoken'].value)
        self.assertEqual(good.status_code,201)
        self.post('/api/logout/',{})
        self.c.get('/api/session/');self.post('/api/login/',{'username':'other','password':'testing-only-password'})
        self.assertEqual(self.c.get(f'/api/incidents/{ix.id}/').status_code,404);self.assertEqual(self.c.get('/api/dashboard/').json()['total'],0)

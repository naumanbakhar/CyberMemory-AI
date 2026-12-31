import csv,io,json,math
from collections import Counter
from datetime import timedelta
from django.contrib.auth import authenticate,login,logout
from django.core.cache import cache
from django.http import JsonResponse,HttpResponse
from django.middleware.csrf import get_token
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect,ensure_csrf_cookie
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Incident,TrainingRun
from .dataset import FEATURES,DATA,SOURCES
from . import ml
@require_http_methods(['GET'])
@ensure_csrf_cookie
def session(request):
    return JsonResponse({'authenticated':request.user.is_authenticated,'username':request.user.get_username(),'csrfToken':get_token(request)})
@require_http_methods(['POST'])
@csrf_protect
def login_view(request):
    try:data=json.loads(request.body); username=str(data.get('username',''))[:150]; password=str(data.get('password',''))[:512]
    except (ValueError,AttributeError):return JsonResponse({'error':'Invalid login request.'},status=400)
    key='login:'+request.META.get('REMOTE_ADDR','local')
    if cache.get(key,0)>=12:return JsonResponse({'error':'Too many attempts. Try again in five minutes.'},status=429)
    user=authenticate(request,username=username,password=password)
    if not user:
        cache.set(key,cache.get(key,0)+1,300);return JsonResponse({'error':'Invalid credentials.'},status=401)
    login(request,user);cache.delete(key)
    return JsonResponse({'username':user.username,'csrfToken':get_token(request)})
@require_http_methods(['POST'])
@csrf_protect
def logout_view(request):
    logout(request);return JsonResponse({'ok':True})
def owned(request):return Incident.objects.filter(owner=request.user)
def serialize(x):
    return {'id':x.id,'timestamp':x.occurred_at.isoformat(),'source':x.source,'host':x.host,'message':x.message,'features':x.features,'predicted':x.predicted,'score':x.score,'probability':x.classification_probability,'cluster':x.cluster,'explanation':x.explanation,'status':x.status,'analyst_label':x.analyst_label,'notes':x.notes}
@api_view(['GET'])
def dashboard(request):
    qs=owned(request); total=qs.count(); alerts=qs.filter(predicted='anomaly').count(); reviewed=qs.exclude(analyst_label=None).count()
    history={}
    for e in qs.values('occurred_at','predicted'):
        k=e['occurred_at'].date().isoformat()
        d=history.setdefault(k,{'date':k,'normal':0,'anomaly':0});d[e['predicted']]+=1
    sources=Counter(qs.filter(predicted='anomaly').values_list('source',flat=True))
    return Response({'total':total,'alerts':alerts,'normal':total-alerts,'reviewed':reviewed,'pending':qs.filter(predicted='anomaly',analyst_label=None).count(),'trend':sorted(history.values(),key=lambda x:x['date'])[-14:],'sources':dict(sources),'recent':[serialize(x) for x in qs.filter(predicted='anomaly')[:8]],'model_ready':(ml.ART/f'user_{request.user.id}.joblib').exists()})
@api_view(['GET'])
def incidents(request):
    qs=owned(request)
    if request.query_params.get('predicted') in ['normal','anomaly']:qs=qs.filter(predicted=request.query_params['predicted'])
    if request.query_params.get('status') in ['unreviewed','confirmed','dismissed']:qs=qs.filter(status=request.query_params['status'])
    q=request.query_params.get('q','')[:100]
    if q:
        from django.db.models import Q
        qs=qs.filter(Q(host__icontains=q)|Q(message__icontains=q)|Q(source__icontains=q))
    try:page=max(1,int(request.query_params.get('page',1)))
    except ValueError:page=1
    return Response({'count':qs.count(),'page':page,'results':[serialize(x) for x in qs[(page-1)*25:page*25]]})
@api_view(['GET'])
def incident(request,pk):
    x=owned(request).filter(pk=pk).first()
    if not x:return Response({'error':'Not found'},status=404)
    memory=list(owned(request).exclude(pk=pk).exclude(analyst_label=None)[:500])
    return Response({**serialize(x),'similar':ml.similar(x,memory)})
@api_view(['POST'])
def feedback(request,pk):
    x=owned(request).filter(pk=pk).first()
    if not x:return Response({'error':'Not found'},status=404)
    label=request.data.get('label')
    if type(label) != int or label not in (0,1):return Response({'error':'label must be 0 or 1'},status=400)
    x.analyst_label=label;x.status='confirmed' if label else 'dismissed';x.notes=str(request.data.get('notes',''))[:1000];x.save(update_fields=['analyst_label','status','notes'])
    return Response(serialize(x))
def parse_rows(text):
    reader=csv.DictReader(io.StringIO(text))
    required={'timestamp','source','host','message',*FEATURES}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):raise ValueError('Missing CSV columns: '+', '.join(sorted(required-set(reader.fieldnames or []))))
    rows=[]
    for i,r in enumerate(reader,2):
        if len(rows)>=2500:raise ValueError('Maximum 2,500 windows per upload.')
        try:
            stamp=parse_datetime(r['timestamp'])
            if not stamp:raise ValueError()
            if timezone.is_naive(stamp):stamp=timezone.make_aware(stamp)
            features={k:float(r[k]) for k in FEATURES}
            if any(not math.isfinite(v) or v<0 or v>1e9 for v in features.values()):raise ValueError()
            if features['hour']>=24 or features['error_rate']>1:raise ValueError()
            if not r['source'] or not r['host'] or not r['message']:raise ValueError()
            rows.append({'occurred_at':stamp,'source':r['source'][:30],'host':r['host'][:100],'message':r['message'][:1000],'features':features})
        except (ValueError,TypeError,KeyError,OverflowError):raise ValueError(f'Invalid row {i}: check timestamp, required values and feature ranges.')
    if not rows:raise ValueError('CSV contains no data.')
    return rows
def import_text(request,text):
    rows=parse_rows(text); bundle=ml.get(request.user.id);pred=ml.predict(bundle,rows)
    Incident.objects.bulk_create([Incident(owner=request.user,**r,**p) for r,p in zip(rows,pred)],batch_size=250)
    return {'imported':len(rows),'anomalies':sum(p['predicted']=='anomaly' for p in pred)}
@api_view(['POST'])
def ingest(request):
    file=request.FILES.get('file')
    if not file or file.size>2*1024*1024:return Response({'error':'Upload a CSV smaller than 2 MB.'},status=400)
    try:return Response(import_text(request,file.read().decode('utf-8-sig')),status=201)
    except (ValueError,UnicodeDecodeError) as e:return Response({'error':str(e)},status=400)
@api_view(['POST'])
def demo(request):
    if owned(request).filter(host__startswith='lab-host-',message__contains=' window: ').exists():return Response({'error':'Demo-like data already exists for this account.'},status=409)
    return Response(import_text(request,(DATA/'demo.csv').read_text()),status=201)
@api_view(['GET'])
def models_info(request):
    b=ml.get(request.user.id)
    runs=TrainingRun.objects.filter(owner=request.user).order_by('-created')[:8]
    return Response({'metrics':b['metrics'],'feedback_available':owned(request).exclude(analyst_label=None).count(),'runs':[{'created':r.created.isoformat(),'feedback_count':r.feedback_count,'metrics':r.metrics} for r in runs]})
@api_view(['POST'])
def train(request):
    use_reviewed=request.data.get('use_feedback',False) is True
    memory=[{**obj.features,'label':obj.analyst_label} for obj in owned(request).exclude(analyst_label=None)[:2500]] if use_reviewed else []
    stats,path=ml.fit(request.user.id,memory)
    TrainingRun.objects.create(owner=request.user,metrics=stats,feedback_count=len(memory),artifact=path)
    return Response({'metrics':stats,'feedback_used':len(memory)})
@api_view(['GET'])
def report(request):
    out=io.StringIO();writer=csv.writer(out);writer.writerow(['id','timestamp','source','host','message','predicted','anomaly_score','classifier_probability','status','analyst_label','notes'])
    def safe(v):
        v=str(v) if v is not None else ''
        return "'"+v if v.lstrip().startswith(('=','+','-','@','\t','\r')) else v
    for x in owned(request).iterator():writer.writerow([x.id,x.occurred_at.isoformat(),safe(x.source),safe(x.host),safe(x.message),x.predicted,x.score,x.classification_probability,x.status,x.analyst_label,safe(x.notes)])
    resp=HttpResponse(out.getvalue(),content_type='text/csv');resp['Content-Disposition']='attachment; filename="cybermemory-report.csv"';return resp

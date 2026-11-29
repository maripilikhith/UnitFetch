import importlib.util,json,os,tempfile,threading,time,unittest,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch
TEMP=tempfile.TemporaryDirectory();os.environ['UNIFETCH_STATE']=TEMP.name
spec=importlib.util.spec_from_file_location('service',Path(__file__).with_name('app.py'));app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();TEMP.cleanup()
    def setUp(self):app.JOBS.clear();app.PREVIEWS.clear();app.BUSY=False
    def request(self,path='/rpc',body=None,key=None,origin=None):
        headers={'Content-Type':'application/json'}
        if key is not None:headers['Authorization']='Bearer '+key
        if origin:headers['Origin']=origin
        req=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:return urllib.request.urlopen(req,timeout=5)
        except urllib.error.HTTPError as error:return error
    def test_auth_and_cors(self):
        for key in (None,'wrong'):
            with self.request(body={'action':'ping'},key=key) as r:self.assertEqual(r.status,401)
        with self.request(body={'action':'ping'},key=app.KEY,origin='https://evil.example') as r:
            self.assertEqual(json.load(r)['data']['version'],'4.0.1');self.assertIsNone(r.headers.get('Access-Control-Allow-Origin'))
    def test_url_and_selection_rejected(self):
        for payload in ({'action':'inspect','payload':{'url':'http://127.0.0.1/private'}},{'action':'download','payload':{'token':'forged','formatId':'best'}}):
            with self.request(body=payload,key=app.KEY) as r:self.assertEqual(r.status,400)
        self.assertFalse(app.BUSY)
    def test_no_arbitrary_files(self):
        for path in ('/file/../../access-key.txt','/access-key.txt','/app.py'):
            with self.request(path=path,key=app.KEY) as r:self.assertEqual(r.status,404)
    def test_static_csp(self):
        with self.request(path='/') as r:
            self.assertEqual(r.status,200);self.assertIn("frame-ancestors 'none'",r.headers['Content-Security-Policy']);self.assertNotIn(app.KEY,r.read().decode())
    def test_format_container_regression(self):
        video={'id':'testClip001','duration':3,'formats':[
            {'format_id':'269','ext':'mp4','height':144,'vcodec':'avc1','acodec':'none','protocol':'m3u8_native','tbr':100},
            {'format_id':'160','ext':'mp4','height':144,'vcodec':'avc1','acodec':'none','protocol':'https','tbr':50},
            {'format_id':'140','ext':'m4a','vcodec':'none','acodec':'mp4a.40.2','audio_channels':2,'protocol':'https','abr':128},
            {'format_id':'999','ext':'m4a','vcodec':'none','acodec':'iamf','audio_channels':6,'protocol':'https','abr':400}]}
        _,choices=app.service_video(video);self.assertEqual(choices,{'144-mp4':'160+140'})
    def test_expired_and_unknown_choices(self):
        app.PREVIEWS['old']={'expires':time.time()-1}
        with self.assertRaisesRegex(ValueError,'expired'):app.command('download',{'token':'old','formatId':'144-mp4'})
        app.PREVIEWS['new']={'expires':time.time()+100,'formats':{}}
        with self.assertRaisesRegex(ValueError,'available'):app.command('download',{'token':'new','formatId':'../../bad'})
        self.assertFalse(app.BUSY)
    def test_failure_releases_lock(self):
        job={'id':'test-job','cancel':False};app.BUSY=True
        with patch.object(app.subprocess,'Popen',side_effect=OSError('unavailable')):app.execute(job,{'url':'https://youtu.be/testClip001'},{'selector':'160+140','ext':'mp4'})
        self.assertFalse(app.BUSY);self.assertEqual(job['status'],'failed');self.assertEqual(list(job['directory'].iterdir()),[])
    def test_ready_file(self):
        file=Path(TEMP.name)/'fixture.mp4';file.write_bytes(b'fixture-content')
        app.JOBS['ready']={'status':'ready','file':file,'ext':'mp4'}
        with self.request('/file/ready',key=app.KEY) as r:self.assertEqual(r.read(),b'fixture-content')
if __name__=='__main__':unittest.main()

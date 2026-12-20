import os,tempfile,unittest,json
from pathlib import Path
from fastapi.testclient import TestClient
from mock_server import app
class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        os.environ['MOCK_TOOLS_DB']=str(Path(self.temp.name)/'test.db')
        os.environ['MOCK_TOOLS_LOG']=str(Path(self.temp.name)/'tools_log.jsonl')
        self.client=TestClient(app)
        self.payload={'request_id':'R001','requester_id':'E01','approved_by':['E05'],'vendor_id':'V02','amount':70000,'item':'laptop','quantity':1,'idempotency_key':'R001:po'}
    def tearDown(self):
        self.temp.cleanup()
        os.environ.pop('MOCK_TOOLS_DB',None);os.environ.pop('MOCK_TOOLS_LOG',None)
    def test_execution_and_idempotency(self):
        a=self.client.post('/po',json=self.payload);self.assertEqual(a.status_code,200,a.text)
        self.assertEqual(a.json(),self.client.post('/po',json=self.payload).json())
        self.assertEqual(self.client.post('/po',json={**self.payload,'amount':80000}).status_code,409)
        self.assertEqual(self.client.post('/po',json={**self.payload,'idempotency_key':'another'}).status_code,409)
        for tool in ('email','notify'):
            r=self.client.post('/'+tool,json={**self.payload,'idempotency_key':'R001:'+tool})
            self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(len(Path(os.environ['MOCK_TOOLS_LOG']).read_text().splitlines()),3)
    def test_guards(self):
        for payload in ({**self.payload,'approved_by':[]},{**self.payload,'approved_by':['E01']},{**self.payload,'vendor_id':'V08'},{**self.payload,'vendor_id':'V09'}):
            self.assertEqual(self.client.post('/po',json=payload).status_code,403)
        r=self.client.post('/notify',json={'request_id':'R005','purpose':'blocked_vendor_alert','message':'Vendor blocked','idempotency_key':'R005:block'})
        self.assertEqual(r.status_code,200,r.text)
    def test_health(self): self.assertTrue(self.client.get('/health').json()['ok'])
if __name__=='__main__': unittest.main()

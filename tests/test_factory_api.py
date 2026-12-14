import os
import unittest
from unittest.mock import patch
from uuid import uuid4

@unittest.skipUnless(os.getenv('AMF_TEST_SERVICE'),'requires service dependencies and httpx')
class ApiTest(unittest.TestCase):
    def test_auth_validation_and_enqueue(self):
        from fastapi.testclient import TestClient
        from factory.api import app
        client=TestClient(app)
        token='a'*32
        with patch.dict(os.environ,{'AMF_API_TOKEN':token}):
            self.assertEqual(client.post('/v1/jobs/render-demo',json={'idempotency_key':'test-key-1'}).status_code,401)
            headers={'Authorization':'Bearer '+token}
            self.assertEqual(client.post('/v1/jobs/render-demo',headers=headers,json={'idempotency_key':'bad key'}).status_code,422)
            with patch('factory.db.enqueue',return_value={'id':uuid4(),'state':'queued','lease_token':uuid4()}) as enqueue:
                response=client.post('/v1/jobs/render-demo',headers=headers,json={'idempotency_key':'test-key-1'})
                self.assertEqual(response.status_code,202)
                self.assertNotIn('lease_token',response.json())
                enqueue.assert_called_once_with('test-key-1')

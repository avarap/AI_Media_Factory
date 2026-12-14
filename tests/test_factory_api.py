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

    def test_workout_endpoint(self):
        from fastapi.testclient import TestClient
        from factory.api import app
        client=TestClient(app)
        token='b'*32
        payload={'idempotency_key':'workout-demo'}
        with patch.dict(os.environ,{'AMF_API_TOKEN':token}):
            endpoint='/v1/jobs/workout/'
            headers={'Authorization':'Bearer '+token}
            self.assertEqual(client.post(endpoint+'fullbody',json=payload).status_code,401)
            self.assertEqual(client.post(endpoint+'other',headers=headers,json=payload).status_code,422)
            with patch('factory.db.enqueue',return_value={'kind':'workout_fullbody'}) as enqueue:
                self.assertEqual(client.post(endpoint+'fullbody',headers=headers,json=payload).status_code,202)
                enqueue.assert_called_once_with('workout-demo','workout_fullbody')
                self.assertEqual(client.post(endpoint+'hombros',headers=headers,json=payload).status_code,409)

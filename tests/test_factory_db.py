import os
import unittest
from uuid import uuid4

@unittest.skipUnless(os.getenv('AMF_TEST_DATABASE_URL'),'requires a disposable PostgreSQL database')
class QueueTest(unittest.TestCase):
    def setUp(self):
        from factory import db
        self.db=db
        os.environ['DATABASE_URL']=os.environ['AMF_TEST_DATABASE_URL']
        with db.connection() as conn:
            name=conn.execute('SELECT current_database() AS name').fetchone()['name']
            if name!='amf_test':
                raise RuntimeError('Test requires disposable database named amf_test, never proyectos')
            conn.execute('TRUNCATE ai_media_factory.job_runs,ai_media_factory.jobs')

    def test_idempotent_enqueue_and_stale_lease(self):
        a=self.db.enqueue('test-demo-1')
        b=self.db.enqueue('test-demo-1')
        self.assertEqual(a['id'],b['id'])
        job=self.db.claim()
        self.assertIsNotNone(job)
        self.assertIsNone(self.db.claim())
        self.assertFalse(self.db.finish(job['id'],uuid4(),result={'ok':True}))
        self.assertTrue(self.db.finish(job['id'],job['lease_token'],result={'ok':True}))
        self.assertEqual(self.db.status(job['id'])['state'],'succeeded')

    def test_expired_lease(self):
        a=self.db.enqueue('test-demo-2')
        first=self.db.claim()
        with self.db.connection() as conn:
            conn.execute("UPDATE ai_media_factory.jobs SET lease_until=now()-interval '1 second' WHERE id=%s",(a['id'],))
        second=self.db.claim()
        self.assertEqual(second['id'],first['id'])
        self.assertNotEqual(second['lease_token'],first['lease_token'])
        self.assertFalse(self.db.finish(a['id'],first['lease_token'],result={'old':True}))
        self.assertTrue(self.db.finish(a['id'],second['lease_token'],result={'new':True}))

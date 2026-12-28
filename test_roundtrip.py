import json
import unittest
from unittest.mock import patch
import roundtrip as rt


class RoundTrip(unittest.TestCase):
    def test_require_private(self):
        info=dict(private=True,id='test/ds',sha='a'*40,usedStorage=50)
        self.assertEqual(rt.require_private(info,'test/ds'),info['sha'])
        for k,v in [('private',False),('private',None),('id','other/ds'),('sha','foo'),('usedStorage',90_000_000_000)]:
            with self.assertRaises(ValueError):
                rt.require_private(dict(info,**{k:v}),'test/ds')

    def test_reject_different_content(self):
        for files in [{},{rt.DEST+n:b'x' for n in rt.CHECKS}]:
            with self.assertRaises(ValueError):
                rt.build_commit(files,'a'*40)

    @patch.object(rt,'inventory',return_value={rt.DEST+'file':b'a'})
    def test_stop_before_send(self,_):
        for paid in (True, None):
            who=dict(type='user',name='test',isPro=paid)
            with patch.object(rt,'request',return_value=json.dumps(who)) as req:
                with self.assertRaises(ValueError):
                    rt.run()
                self.assertEqual(req.call_count,1)


    @patch.object(rt,'inventory',return_value={rt.DEST+'file':b'a'})
    def test_free_account_does_not_authorize_dataset(self,_):
        for name in ('test','other'):
            who=dict(type='user',name=name,isPro=False)
            with patch.object(rt,'request',return_value=json.dumps(who)) as req:
                with self.assertRaises(PermissionError):
                    rt.run()
                req.assert_called_once_with('/api/whoami-v2')

    def test_no_dataset_request_or_post(self):
        with patch.object(rt,'build_opener') as opener:
            for path,data in [('/api/datasets/test/lake-test',None),('/api/whoami-v2',b'x')]:
                with self.assertRaises(PermissionError):
                    rt.request(path,data)
            opener.assert_not_called()

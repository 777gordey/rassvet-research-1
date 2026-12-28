"""Read-only, bounded service check. Report categories only."""
import json
import os
import re
import sys
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError


class FixedHost(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check(path, auth=False):
    headers = {'User-Agent': 'archive-integration-check/1.0'}
    if auth:
        headers['Authorization']='Bearer '+os.environ['HUB_WRITE']
    req = Request('https://huggingface.co'+path,headers=headers)
    with build_opener(FixedHost()).open(req,timeout=12) as response:
        return json.loads(response.read(1000000))


def run():
    print('Phase: public API',flush=True)
    check('/api/datasets?limit=1')
    print('Phase: authenticated account',flush=True)
    user=check('/api/whoami-v2',True)
    if user.get('isPro') is not False or user.get('type')!='user':
        raise ValueError()
    owner=user.get('name','')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}',owner):
        raise ValueError()
    print('Phase: private dataset metadata',flush=True)
    meta=check('/api/datasets/'+owner+'/lake-test',True)
    if meta.get('private') is not True or meta.get('id')!=owner+'/lake-test':
        raise ValueError()
    print('Private test dataset verified. No changes.')


if __name__=='__main__':
    try:
        run()
    except HTTPError as error:
        message=error.read(4096).lower()
        result='unclassified'
        for part,category in [(b'disabled','disabled'),(b'invalid','invalid'),
                              (b'revoked','revoked'),(b'expired','expired'),
                              (b'suspended','suspended'),(b'confirm','confirmation-required'),
                              (b'rate limit','rate-limit'),(b'forbidden','forbidden')]:
            if part in message:
                result=category
                break
        print('Service refused request',int(error.code),result)
        sys.exit(1)
    except Exception as error:
        print('Preflight stopped',type(error).__name__)
        sys.exit(1)

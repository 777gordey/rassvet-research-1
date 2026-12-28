"""Private integration test. No redirects, owner disclosure or credential logging."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

CHECKS = {
    'BTCUSDT.csv':'5ca363bc432b04081fe9614a6b20cfc73642330086f7ad5c3eebcdc547679173',
    'ETHUSDT.csv':'1e7255ab22b71ca39c26102e320516b8b335652b5a6726461ac81a89fc077dc1',
    'SOLUSDT.csv':'eec8af190dcb347983078099eda2e89ad53ce88a502ca1d23d64b8a41e73057b',
}
DEST = 'format-check/um-1m-20230101-v1/'
LIMIT = 1000000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(path, data=None):
    token = os.environ['HUB_WRITE']
    if not token:
        raise ValueError()
    headers = {'Authorization':'Bearer '+token, 'User-Agent':'private-fixture-check/1'}
    if data is not None:
        headers['Content-Type']='application/x-ndjson'
    req=Request('https://huggingface.co'+path, data=data, headers=headers)
    with build_opener(NoRedirect()).open(req,timeout=20) as response:
        value=response.read(LIMIT+1)
        if response.status not in (200,201) or len(value)>LIMIT:
            raise ValueError()
    return value


def require_private(info, repo):
    if info.get('private') is not True or info.get('id')!=repo:
        raise ValueError()
    revision=info.get('sha') or ''
    if not re.fullmatch('[a-f0-9]{40}',revision):
        raise ValueError()
    if not 0 <= info.get('usedStorage',-1) < 90_000_000_000:
        raise ValueError()
    return revision


def inventory():
    result={}
    for fn,digest in CHECKS.items():
        payload=Path(fn).read_bytes()
        if sha256(payload).hexdigest()!=digest:
            raise ValueError()
        result[DEST+fn]=payload
    return result


def build_commit(fixtures,parent):
    if set(fixtures)!={DEST+n for n in CHECKS}:
        raise ValueError()
    lines=[dict(key='header',value=dict(summary='Verify a pinned, one-day reader fixture',
                                        description='',parentCommit=parent))]
    for path,data in sorted(fixtures.items()):
        if sha256(data).hexdigest()!=CHECKS[path[len(DEST):]]:
            raise ValueError()
        lines.append(dict(key='file',value=dict(encoding='base64',path=path,
                          content=b64encode(data).decode('ascii'))))
    return b''.join(json.dumps(x).encode()+b'\n' for x in lines)


def run():
    fixtures=inventory()
    print('Validated three fixed fixtures.',flush=True)
    auth=json.loads(request('/api/whoami-v2'))
    owner=auth['name']
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}',owner) or auth.get('type')!='user':
        raise ValueError()
    if auth.get('isPro') is not False:
        print('Stop: no confirmed free personal tier.')
        raise ValueError()
    print('Personal free account verified.',flush=True)
    repo=owner+'/lake-test'
    url='/api/datasets/'+repo
    info=json.loads(request(url))
    parent=require_private(info,repo)
    print('Private dataset confirmed.',flush=True)
    existing={f['rfilename'] for f in info['siblings']}
    collisions=existing.intersection(fixtures)
    if collisions and collisions!=set(fixtures):
        raise ValueError()
    if not collisions:
        print('No existing fixture paths. Submitting one atomic commit.',flush=True)
        result=json.loads(request(url+'/commit/main',build_commit(fixtures,parent)))
        revision=result['commitOid']
    else:
        print('Existing fixture paths. Read-only verification.',flush=True)
        revision=parent
    if not re.fullmatch('[a-f0-9]{40}',revision):
        raise ValueError()
    current=json.loads(request(url+'/revision/'+revision))
    if require_private(current,repo)!=revision:
        raise ValueError()
    for path,data in fixtures.items():
        received=request('/datasets/'+repo+'/raw/'+revision+'/'+path)
        if received!=data:
            raise ValueError()
        print('Verified',path.split('/')[-1],len(received),sha256(received).hexdigest())
    print('Private readback complete. Revision fingerprint',sha256(revision.encode()).hexdigest())


if __name__=='__main__':
    try:
        run()
    except HTTPError as exc:
        print('Stopped. Service status',int(exc.code))
        sys.exit(1)
    except Exception as exc:
        print('Stopped without displaying account information.',type(exc).__name__)
        sys.exit(1)

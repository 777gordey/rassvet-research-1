"""Build three small UTC price fixtures after checking the public source."""
from hashlib import sha256
import csv
import io
import zipfile
from pathlib import Path
from verify import ROOT, SYMBOLS, get, verify, MAX_BYTES

PINS = {
    'BTCUSDT':'b7b04483464b36c89f519bf35d6461d278c709577562108b6a00fb786b92e6a6',
    'ETHUSDT':'0f501c198dd70e9330e698d62fbaeaf8b4b94275a4157b859f9fc3de0498dfe4',
    'SOLUSDT':'acf6b7517063dd1e21e4eb0f8955703ec5d344a2b81c8dd008840675a9f0b2f7',
}


def normalize(sym, data):
    verify(data, PINS[sym], sym, '2023-01')
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('symbol', 'open_ms', 'close', 'volume'))
    with zipfile.ZipFile(io.BytesIO(data)) as z, z.open(z.namelist()[0]) as member:
        source = csv.DictReader(io.TextIOWrapper(member, encoding='utf-8-sig'))
        for i, row in enumerate(source):
            if i == 1440:
                break
            writer.writerow([sym, row['open_time'], row['close'], row['volume']])
    result = out.getvalue().encode()
    if result.count(b'\n') != 1441 or len(result)>200000:
        raise ValueError('unexpected normalized stream')
    return result


if __name__ == '__main__':
    for symbol in SYMBOLS:
        name = symbol+'-1m-2023-01.zip'
        url = ROOT+'/'+symbol+'/1m/'+name
        if get(url+'.CHECKSUM', 512).decode('ascii').split()[0] != PINS[symbol]:
            raise ValueError('upstream changed')
        body = normalize(symbol, get(url, MAX_BYTES))
        with Path(symbol+'.csv').open('xb') as f:
            f.write(body)
        print(symbol, 1440, len(body), sha256(body).hexdigest())

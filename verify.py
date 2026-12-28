"""Small, bounded format check for a public monthly USD-M archive."""
import calendar
import csv
import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO, TextIOWrapper
import re
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = 'https://data.binance.vision/data/futures/um/monthly/klines'
SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT')
MAX_BYTES = 8 * 1024 * 1024


def get(url, limit):
    with urlopen(url, timeout=25) as response:
        if response.geturl() != url:
            raise ValueError('unexpected redirect')
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError('input size outside limit')
    return data


def verify(payload, checksum, symbol, month):
    if symbol not in SYMBOLS or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}', month):
        raise ValueError('invalid instrument or month')
    name = f'{symbol}-1m-{month}.csv'
    if len(payload) > MAX_BYTES or hashlib.sha256(payload).hexdigest() != checksum:
        raise ValueError('archive checksum or size')
    year, m = map(int, month.split('-'))
    start = int(datetime(year, m, 1, tzinfo=timezone.utc).timestamp()) * 1000
    expected = calendar.monthrange(year, m)[1] * 1440
    count = 0
    with ZipFile(BytesIO(payload)) as archive:
        if archive.namelist() != [name] or archive.getinfo(name).file_size > 32 * 1024 * 1024:
            raise ValueError('unexpected member')
        with archive.open(name) as member, TextIOWrapper(member, encoding='utf-8-sig') as stream:
            for line, row in enumerate(csv.reader(stream)):
                if line == 0 and row and row[0] == 'open_time':
                    if len(row) != 12 or row[4] != 'close' or row[6] != 'close_time':
                        raise ValueError('unexpected header')
                    continue
                if len(row) != 12 or int(row[0]) != start + count * 60000:
                    raise ValueError('unexpected schema or minute')
                if int(row[6]) != int(row[0]) + 59999:
                    raise ValueError('invalid end')
                op, hi, lo, cl, vol = (Decimal(v) for v in row[1:6])
                if not all(v.is_finite() for v in (op, hi, lo, cl, vol)):
                    raise ValueError('non-finite')
                if not (0 < lo <= min(op, cl) <= max(op, cl) <= hi and vol >= 0):
                    raise ValueError('invalid candle')
                count += 1
    if count != expected:
        raise ValueError('incomplete calendar month')
    return count


def check_remote(symbol, month):
    if symbol not in SYMBOLS or month != '2023-01':
        raise ValueError('unsupported fixture')
    name = f'{symbol}-1m-{month}.zip'
    url = f'{ROOT}/{symbol}/1m/{name}'
    parts = get(url + '.CHECKSUM', 512).decode('ascii').strip().split()
    if len(parts) != 2 or parts[1].lstrip('*') != name or not re.fullmatch('[a-fA-F0-9]{64}', parts[0]):
        raise ValueError('invalid checksum metadata')
    expected = parts[0].lower()
    payload = get(url, MAX_BYTES)
    count = verify(payload, expected, symbol, month)
    print(symbol, month, count, len(payload), expected, flush=True)


if __name__ == '__main__':
    for market in SYMBOLS:
        check_remote(market, '2023-01')


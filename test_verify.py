import hashlib
from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED
import verify


class PublicFixtureTests(unittest.TestCase):
    def fixture(self, count=44640, step=60000):
        output = BytesIO()
        with ZipFile(output, 'w', ZIP_DEFLATED) as z:
            z.writestr('BTCUSDT-1m-2023-01.csv', ''.join(
                f'{t},1,2,1,2,3,{t+59999},6,1,0,0,0\n'
                for t in (1672531200000+i*step for i in range(count))))
        data = output.getvalue()
        return data, hashlib.sha256(data).hexdigest()

    def test_valid_after_failure(self):
        args = self.fixture()
        for _ in range(2):
            self.assertEqual(verify.verify(*args, 'BTCUSDT', '2023-01'), 44640)
            with self.assertRaises(ValueError):
                verify.verify(args[0], '0'*64, 'BTCUSDT', '2023-01')

    def test_gap_duplicate_and_short(self):
        for data in (self.fixture(3,120000), self.fixture(2,0), self.fixture(3)):
            with self.assertRaises(ValueError):
                verify.verify(*data, 'BTCUSDT', '2023-01')

    def test_wrong_symbol_and_metadata(self):
        with self.assertRaises(ValueError):
            verify.verify(*self.fixture(1), 'ETHUSDT', '2023-01')
        with patch.object(verify, 'get', return_value=b'bad metadata'):
            with self.assertRaises(ValueError):
                verify.check_remote('BTCUSDT', '2023-01')


# Archive reader integration test

This Python reader checks three fixed one-minute markets in the January 2023
[public archive](https://github.com/binance/binance-public-data).
Run 'python3 -B -m unittest -v' for offline tests. No secret is needed.

The owner-only manual workflow on main runs tests and a read-only service check.
Dataset access and uploads are disabled. No new requests run on push.

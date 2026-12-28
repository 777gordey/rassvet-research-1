# Archive reader integration test

Checks a Python USD-M one-minute dataset reader against a fixed January 2023 [public archive](https://github.com/binance/binance-public-data). Tests normalize a single UTC day for three markets. A guarded integration check compares those small fixtures against a private dataset. It accepts only the pinned file digests. Partial collisions, changed input, non-private destinations and uncertain account status fail closed. There are no order or trading endpoints.

Run `python3 -B -m unittest -v` for offline tests. No secrets are needed for those tests. The private integration step is restricted to the owner's main branch.

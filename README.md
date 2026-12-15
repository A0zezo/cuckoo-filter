# cuckoo-filter

A cuckoo filter: a probabilistic set that supports deletion, unlike a bloom filter. Each item is
stored as a short fingerprint in one of two buckets, the second derived from the fingerprint, so
occupants can be moved without knowing the original key.

## Layout

```
cuckoo/filter.py     CuckooFilter with add, contains, remove, load factor, kick counters
tests/test_filter.py 8 tests: no false negatives, false positive rate, deletions, crowding
demo.py             the runs whose output is below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
inserted 50000 of 50000 keys in 108 ms
  load factor 0.379, kicks 30, failed inserts 0
  false negatives among inserted keys: 0
  50,000 membership tests in 67 ms (1.35 us each)
  false positives among 50,000 absent keys: 611 (1.22%), 98 ms

false positive rate against fingerprint width, at the same load
  bits     rate   KiB for 50k keys
     4   19.06%               22.1
     8    1.25%               48.5
    12    0.12%               73.2

deletion is the reason to prefer this over a bloom filter
  before: ['alpha', 'beta', 'gamma']
  after removing beta: ['alpha', 'gamma']
  size now 2; removing it again returns False

memory against a Python set of the same keys
  cuckoo filter fingerprints: 49 KiB
  python set table: 2048 KiB plus the strings themselves
```

`python -m pytest -q`:

```
8 passed in 0.04s
```

## What the numbers say

- 50,000 keys fit in a 100,000-slot filter at a 0.379 load factor, with 30 kicks during insertion
  and no failed inserts.
- No false negatives among the inserted keys, which is the guarantee: a filter that loses an item it
  holds is broken.
- False positive rate tracks fingerprint width: 19.06 percent at 4 bits, 1.25 percent at 8 bits,
  0.12 percent at 12 bits, for 22, 48 and 73 KiB of fingerprints respectively.
- Membership tests cost 1.35 us each in pure Python, and deletion works: removing `beta` takes it out
  and a second removal returns False.
- Memory is the point: 49 KiB of fingerprints against a 2 MiB Python set table for the same 50,000
  keys, before the strings themselves.

## Limits

- No counting: two insertions of the same item are one entry, and removing one removes it entirely.
- Insertion can fail at high load, and there is no eviction or resize. The demo shows the failure
  mode with a small filter and few kicks.
- Fingerprints come from blake2b, which is slower than the non-cryptographic hashes real
  implementations use.
- Bucket bookkeeping is Python lists, so the memory figure counts fingerprints only, not the
  surrounding objects.

"""Load factor, false positives, deletions and the cost of a kick."""
import random
import sys
import time

from cuckoo import CuckooFilter

rng = random.Random(0)
present = [f"user{i}" for i in range(50000)]
absent = [f"ghost{i}" for i in range(50000)]

f = CuckooFilter(capacity=100000, bucket_size=4, fingerprint_bits=8, seed=1)
t0 = time.perf_counter()
inserted = sum(1 for item in present if f.add(item))
insert_ms = (time.perf_counter() - t0) * 1000
print(f"inserted {inserted} of {len(present)} keys in {insert_ms:.0f} ms")
print(f"  load factor {f.load_factor:.3f}, kicks {f.kicks}, failed inserts {f.insert_failures}")

t0 = time.perf_counter()
missing = sum(1 for item in present if item not in f)
lookup_ms = (time.perf_counter() - t0) * 1000
print(f"  false negatives among inserted keys: {missing}")
print(f"  50,000 membership tests in {lookup_ms:.0f} ms ({lookup_ms / 50000 * 1000:.2f} us each)")

t0 = time.perf_counter()
false_positives = sum(1 for item in absent if item in f)
fp_ms = (time.perf_counter() - t0) * 1000
print(f"  false positives among 50,000 absent keys: {false_positives} "
      f"({false_positives / 50000:.2%}), {fp_ms:.0f} ms")

print()
print("false positive rate against fingerprint width, at the same load")
print(f"{'bits':>6}{'rate':>9}{'KiB for 50k keys':>19}")
for bits in (4, 8, 12):
    small = CuckooFilter(capacity=100000, bucket_size=4, fingerprint_bits=bits, seed=2)
    for item in present:
        small.add(item)
    rate = sum(1 for item in absent[:20000] if item in small) / 20000
    print(f"{bits:>6}{rate:>9.2%}{small.memory_bytes() / 1024:>19.1f}")

print()
print("deletion is the reason to prefer this over a bloom filter")
f2 = CuckooFilter(capacity=1000, seed=3)
for item in ("alpha", "beta", "gamma"):
    f2.add(item)
print(f"  before: {[item for item in ('alpha', 'beta', 'gamma') if item in f2]}")
f2.remove("beta")
print(f"  after removing beta: {[item for item in ('alpha', 'beta', 'gamma') if item in f2]}")
print(f"  size now {len(f2)}; removing it again returns {f2.remove('beta')}")

print()
print("memory against a Python set of the same keys")
reference = set(present)
print(f"  cuckoo filter fingerprints: {f.memory_bytes() / 1024:.0f} KiB")
print(f"  python set table: {sys.getsizeof(reference) / 1024:.0f} KiB "
      f"plus the strings themselves")

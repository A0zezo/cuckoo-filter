"""A cuckoo filter: a probabilistic set that supports deletion.

Each item gets a short fingerprint stored in one of two buckets, the second derived from the
fingerprint itself so a stored fingerprint can be moved without knowing the original key.
Insertion kicks occupants to their alternate bucket, which is why a filter can fill up before it
is full: the load factor is capped well below 1.
"""
from __future__ import annotations

import hashlib
import random


def fingerprint(item: str, bits: int = 8) -> int:
    if not isinstance(item, str):
        raise TypeError("items must be strings")
    if not 1 <= bits <= 32:
        raise ValueError("bits must be between 1 and 32")
    digest = hashlib.blake2b(item.encode(), digest_size=8).digest()
    value = int.from_bytes(digest, "little")
    return value % ((1 << bits) - 1) + 1          # 0 is reserved for "empty"


class CuckooFilter:
    def __init__(self, capacity: int = 1024, bucket_size: int = 4, fingerprint_bits: int = 8,
                 max_kicks: int = 500, seed: int = 0):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        if bucket_size < 1:
            raise ValueError("bucket_size must be at least 1")
        if max_kicks < 1:
            raise ValueError("max_kicks must be at least 1")
        self.bucket_size = bucket_size
        self.fingerprint_bits = fingerprint_bits
        self.max_kicks = max_kicks
        self.bucket_count = 1
        while self.bucket_count * bucket_size < capacity:
            self.bucket_count *= 2
        self.buckets: list[list[int]] = [[] for _ in range(self.bucket_count)]
        self.rng = random.Random(seed)
        self.size = 0
        self.kicks = 0
        self.insert_failures = 0

    # ---------- hashing ----------
    def _index(self, item: str) -> int:
        digest = hashlib.blake2b(b"i" + item.encode(), digest_size=8).digest()
        return int.from_bytes(digest, "little") % self.bucket_count

    def _alternate(self, index: int, fp: int) -> int:
        digest = hashlib.blake2b(b"a" + fp.to_bytes(4, "little"), digest_size=8).digest()
        return (index ^ (int.from_bytes(digest, "little") % self.bucket_count)) % self.bucket_count

    # ---------- interface ----------
    def add(self, item: str) -> bool:
        fp = fingerprint(item, self.fingerprint_bits)
        first = self._index(item)
        second = self._alternate(first, fp)
        if fp in self.buckets[first] or fp in self.buckets[second]:
            return True                              # already present, filters are sets
        for index in (first, second):
            if len(self.buckets[index]) < self.bucket_size:
                self.buckets[index].append(fp)
                self.size += 1
                return True
        index = self.rng.choice((first, second))
        for _ in range(self.max_kicks):
            position = self.rng.randrange(len(self.buckets[index]))
            self.buckets[index][position], fp = fp, self.buckets[index][position]
            index = self._alternate(index, fp)
            self.kicks += 1
            if len(self.buckets[index]) < self.bucket_size:
                self.buckets[index].append(fp)
                self.size += 1
                return True
        self.insert_failures += 1
        return False

    def __contains__(self, item: str) -> bool:
        fp = fingerprint(item, self.fingerprint_bits)
        first = self._index(item)
        return fp in self.buckets[first] or fp in self.buckets[self._alternate(first, fp)]

    def remove(self, item: str) -> bool:
        """Delete one occurrence. Cuckoo filters cannot count, so this is a single removal."""
        fp = fingerprint(item, self.fingerprint_bits)
        first = self._index(item)
        for index in (first, self._alternate(first, fp)):
            if fp in self.buckets[index]:
                self.buckets[index].remove(fp)
                self.size -= 1
                return True
        return False

    def __len__(self):
        return self.size

    @property
    def load_factor(self) -> float:
        return self.size / (self.bucket_count * self.bucket_size)

    def memory_bytes(self) -> int:
        """Fingerprints at their bit width, ignoring Python object overhead."""
        return self.size * self.fingerprint_bits // 8

    def __repr__(self):
        return (f"CuckooFilter(size={self.size}, buckets={self.bucket_count}, "
                f"load={self.load_factor:.2f})")

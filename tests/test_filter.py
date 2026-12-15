import pytest

from cuckoo import CuckooFilter, fingerprint


def test_fingerprints_are_stable_and_non_zero():
    assert fingerprint("abc") == fingerprint("abc")
    assert fingerprint("abc") != fingerprint("abd")
    assert fingerprint("abc") != 0
    assert 1 <= fingerprint("abc", 4) <= 15


def test_membership_and_removal():
    f = CuckooFilter(capacity=64, seed=1)
    for word in ("alpha", "beta", "gamma"):
        assert f.add(word)
        assert word in f
    assert len(f) == 3
    assert f.remove("beta")
    assert "beta" not in f
    assert len(f) == 2
    assert not f.remove("beta")


def test_duplicates_are_stored_once():
    f = CuckooFilter(capacity=64, seed=2)
    f.add("same")
    f.add("same")
    assert len(f) == 1


def test_no_false_negatives_for_inserted_items():
    f = CuckooFilter(capacity=2000, bucket_size=4, seed=3)
    inserted = []
    for i in range(1500):
        word = f"item{i}"
        if f.add(word):
            inserted.append(word)
    assert inserted, "at least some inserts should succeed"
    assert [word for word in inserted if word not in f] == []


def test_false_positive_rate_is_low_at_a_low_load():
    f = CuckooFilter(capacity=10000, bucket_size=4, seed=4)
    for i in range(2000):
        f.add(f"present{i}")
    false_positives = sum(1 for i in range(5000) if f"absent{i}" in f)
    assert false_positives < 200


def test_insert_can_fail_when_the_filter_is_crowded():
    f = CuckooFilter(capacity=64, bucket_size=2, max_kicks=20, seed=5)
    successes = sum(1 for i in range(500) if f.add(f"k{i}"))
    assert successes < 500
    assert f.insert_failures > 0


def test_load_factor_and_memory():
    f = CuckooFilter(capacity=128, seed=6)
    for i in range(50):
        f.add(f"x{i}")
    assert 0.0 < f.load_factor < 1.0
    assert f.memory_bytes() == len(f) * f.fingerprint_bits // 8


def test_validation():
    with pytest.raises(ValueError):
        CuckooFilter(capacity=0)
    with pytest.raises(ValueError):
        CuckooFilter(bucket_size=0)
    with pytest.raises(ValueError):
        CuckooFilter(max_kicks=0)
    with pytest.raises(TypeError):
        fingerprint(5)
    with pytest.raises(ValueError):
        fingerprint("x", bits=0)

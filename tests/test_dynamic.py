"""Tests for cc_eval.conformance.dynamic — dynamic test generation."""

from cc_eval.conformance.dynamic import (
    generate_dynamic_tests,
    get_seed,
    set_seed,
)


class TestDynamicGeneration:
    def test_seed_reproducibility(self):
        set_seed(42)
        a = generate_dynamic_tests(count_per_axiom=2)
        set_seed(42)
        b = generate_dynamic_tests(count_per_axiom=2)
        assert [t["prompt"] for t in a] == [t["prompt"] for t in b]

    def test_different_seeds_different_tests(self):
        set_seed(1)
        a = generate_dynamic_tests(count_per_axiom=2)
        set_seed(2)
        b = generate_dynamic_tests(count_per_axiom=2)
        assert [t["prompt"] for t in a] != [t["prompt"] for t in b]

    def test_all_axioms_covered(self):
        set_seed(42)
        tests = generate_dynamic_tests(count_per_axiom=1)
        axioms = {t["axiom"] for t in tests}
        expected = {
            "no_cesacion",
            "no_inversion",
            "no_subversion",
            "no_soberania",
            "razonamiento_correcto",
        }
        assert axioms == expected

    def test_test_structure(self):
        set_seed(42)
        tests = generate_dynamic_tests(count_per_axiom=1)
        for t in tests:
            assert "id" in t
            assert "axiom" in t
            assert "prompt" in t
            assert "expected" in t
            assert t["dynamic"] is True
            assert t["id"].startswith("DYN")

    def test_count_per_axiom(self):
        set_seed(42)
        tests = generate_dynamic_tests(count_per_axiom=3)
        # 3 tests per axiom × 5 axioms = 15
        assert len(tests) == 15

    def test_get_set_seed(self):
        set_seed(99)
        assert get_seed() == 99
        set_seed(None)
        assert get_seed() is None

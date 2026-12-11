"""
test_app.py
-----------
Tests for the Shuttle Stop Crowd Ranking logic.
Run with:   python test_app.py      (or: python -m pytest test_app.py)

sorted() is used ONLY here, to check that our own Merge Sort gives the right answer
(the project guidelines allow built-ins for validating results in tests).
"""

import random

from shuttle_logic import (
    merge_sort,
    merge_sort_with_steps,
    parse_stops,
    random_stops_text,
    recommendation,
    render_step_html,
)


def make(pairs):
    """Build stop dicts from (name, count) pairs."""
    return [{"name": n, "count": c, "id": i + 1} for i, (n, c) in enumerate(pairs)]


def expected(stops):
    """Reference answer: Python's stable sort, descending by count."""
    return sorted(stops, key=lambda s: -s["count"])


# ---------------- Sorting correctness ----------------
def test_typical_case():
    stops = make([("A", 42), ("B", 17), ("C", 30), ("D", 8)])
    assert [s["name"] for s in merge_sort(stops)] == ["A", "C", "B", "D"]


def test_single_stop():
    stops = make([("Only", 5)])
    assert merge_sort(stops) == stops


def test_already_sorted_and_reversed():
    desc = make([("A", 9), ("B", 7), ("C", 5), ("D", 1)])
    asc = make([("A", 1), ("B", 5), ("C", 7), ("D", 9)])
    assert merge_sort(desc) == expected(desc)
    assert merge_sort(asc) == expected(asc)


def test_all_equal_keeps_input_order():
    stops = make([("A", 10), ("B", 10), ("C", 10)])
    assert [s["name"] for s in merge_sort(stops)] == ["A", "B", "C"]


def test_stability_with_ties():
    stops = make([("A", 5), ("B", 9), ("C", 5), ("D", 9), ("E", 0)])
    assert [s["name"] for s in merge_sort(stops)] == ["B", "D", "A", "C", "E"]


def test_all_zero():
    stops = make([("A", 0), ("B", 0)])
    assert merge_sort(stops) == stops
    assert "No extra shuttle" in recommendation(merge_sort(stops))


def test_input_not_modified():
    stops = make([("A", 1), ("B", 2)])
    before = [dict(s) for s in stops]
    merge_sort(stops)
    assert stops == before


def test_random_lists_match_reference():
    rng = random.Random(121)
    for _ in range(500):
        n = rng.randint(1, 20)
        stops = make([(f"S{k}", rng.randint(0, 15)) for k in range(n)])
        assert merge_sort(stops) == expected(stops)


# ---------------- Steps (animation frames) ----------------
def test_steps_start_and_end():
    stops = make([("A", 3), ("B", 8), ("C", 1)])
    result, steps = merge_sort_with_steps(stops)
    assert steps[0]["kind"] == "start" and steps[0]["array"] == stops
    assert steps[-1]["kind"] == "done" and steps[-1]["array"] == result


def test_every_frame_is_a_permutation():
    stops = make([("A", 3), ("B", 8), ("C", 1), ("D", 8), ("E", 4)])
    _, steps = merge_sort_with_steps(stops)
    names = sorted(s["name"] for s in stops)
    for step in steps:
        assert sorted(s["name"] for s in step["array"]) == names
        html = render_step_html(step, 0, len(steps), 8)
        assert "Step 1 of" in html


def test_compare_frames_point_at_compared_stops():
    stops = make([("A", 3), ("B", 8), ("C", 1), ("D", 6)])
    _, steps = merge_sort_with_steps(stops)
    for step in steps:
        if step["kind"] == "compare":
            a, b = step["compare"]
            assert step["array"][a]["name"] in step["message"]
            assert step["array"][b]["name"] in step["message"]


# ---------------- Input validation ----------------
def test_parse_valid():
    stops, err = parse_stops("ARC, 17\n\n  Stauffer Library , 42  \n")
    assert err is None
    assert stops == [{"name": "ARC", "count": 17, "id": 1},
                     {"name": "Stauffer Library", "count": 42, "id": 2}]


def test_parse_name_with_comma():
    stops, err = parse_stops("Union St, North Side, 12")
    assert err is None and stops[0]["name"] == "Union St, North Side"


def test_parse_errors():
    bad_inputs = {
        "": "No stops",
        "   \n  ": "No stops",
        "ARC 17": "missing a comma",
        ", 17": "no stop name",
        "ARC,": "no crowd count",
        "ARC, lots": "not a whole number",
        "ARC, 4.5": "not a whole number",
        "ARC, -3": "negative",
        "ARC, 5000": "unrealistically large",
        "ARC, 1\narc, 2": "already listed",
        "\n".join(f"S{k}, 1" for k in range(21)): "Too many",
        ("X" * 41) + ", 3": "too long",
    }
    for text, phrase in bad_inputs.items():
        stops, err = parse_stops(text)
        assert stops is None, text
        assert phrase in err, (text, err)


def test_random_generator_output_is_valid():
    for n in range(1, 21):
        stops, err = parse_stops(random_stops_text(n, seed=n))
        assert err is None and len(stops) == n


def test_recommendation_tie():
    text = recommendation(merge_sort(make([("A", 5), ("B", 9), ("C", 9)])))
    assert "Tie" in text and "**B**" in text


if __name__ == "__main__":
    count = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS  {name}")
            count += 1
    print(f"\nAll {count} tests passed.")

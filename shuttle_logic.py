"""
shuttle_logic.py
----------------
Core logic for the Shuttle Stop Crowd Ranking app (CISC 121 project).

This file has NO Gradio code, so it can be tested on its own (see test_app.py).
It contains:
  1. Input parsing + validation         -> parse_stops()
  2. Random test-data generation        -> random_stops_text()
  3. Merge Sort that records each step  -> merge_sort_with_steps()
  4. Helpers that turn results into text/HTML for the GUI

Data structure used everywhere:
  A "stop" is a dict: {"name": str, "count": int, "id": int}
    - name  : the shuttle stop name, e.g. "Stauffer Library"
    - count : estimated number of people waiting (non-negative integer)
    - id    : the stop's original position in the user's input (1, 2, 3, ...)
              (used to show that Merge Sort is stable: ties keep input order)
  The full dataset is a Python list of these dicts.

NOTE: No built-in sorting (sorted(), list.sort(), etc.) is used anywhere here.
"""

import html
import random

# ---------------------------------------------------------------------------
# Limits for user input (kept small so the animation stays easy to follow)
# ---------------------------------------------------------------------------
MIN_STOPS = 1
MAX_STOPS = 20
MAX_COUNT = 999
MAX_NAME_LENGTH = 40

# Stop names used by the "Generate random stops" button
CAMPUS_STOPS = [
    "Stauffer Library", "ARC", "Union St & University Ave", "Jean Royce Hall",
    "West Campus", "Goodes Hall", "Mitchell Hall", "Leonard Hall",
    "Victoria Hall", "Duncan McArthur Hall", "BioSciences Complex",
    "Chernoff Hall", "KGH", "Princess & Division", "Kingston Centre",
    "Main Gate", "Isabel Bader Centre", "Tindall Field", "Summerhill",
    "Waterfront Pathway",
]


# ===========================================================================
# 1. INPUT PARSING + VALIDATION
# ===========================================================================
def parse_stops(text):
    """
    Turn the user's text box into a list of stop dicts.

    Expected format: one stop per line ->  stop_name, crowd_count
    Example:
        Stauffer Library, 42
        ARC, 17

    Returns (stops, error_message).
      - On success: (list_of_stops, None)
      - On failure: (None, "helpful message explaining what is wrong")
    """
    if text is None or text.strip() == "":
        return None, ("No stops entered. Type one stop per line like "
                      "`Stauffer Library, 42`, or click **Generate random stops**.")

    stops = []
    seen_names = {}  # lower-cased name -> line number (to catch duplicates)
    line_number = 0

    for raw_line in text.splitlines():
        line_number += 1
        line = raw_line.strip()
        if line == "":
            continue  # ignore blank lines

        # Split on the LAST comma so names can contain commas,
        # e.g. "Union St, North Side, 12" -> name "Union St, North Side", count "12"
        parts = line.rsplit(",", 1)
        if len(parts) != 2:
            return None, (f"Line {line_number} (`{line}`) is missing a comma. "
                          "Use the format `stop_name, crowd_count`.")

        name = parts[0].strip()
        count_text = parts[1].strip()

        if name == "":
            return None, f"Line {line_number} (`{line}`) has no stop name before the comma."
        if len(name) > MAX_NAME_LENGTH:
            return None, (f"Line {line_number}: the stop name is too long "
                          f"(max {MAX_NAME_LENGTH} characters).")
        if count_text == "":
            return None, f"Line {line_number} (`{line}`) has no crowd count after the comma."

        # The crowd count must be a whole number (no decimals, no words)
        try:
            count = int(count_text)
        except ValueError:
            return None, (f"Line {line_number}: crowd count `{count_text}` is not a whole number. "
                          "Use a number like `0`, `15` or `42`.")

        if count < 0:
            return None, f"Line {line_number}: crowd count can't be negative (got {count})."
        if count > MAX_COUNT:
            return None, (f"Line {line_number}: crowd count {count} is unrealistically large "
                          f"(max {MAX_COUNT}).")

        # Duplicate stop names would make the ranking confusing
        key = name.lower()
        if seen_names.get(key) is not None:
            return None, (f"Line {line_number}: the stop `{name}` is already listed on "
                          f"line {seen_names[key]}. Each stop should appear once.")
        seen_names[key] = line_number

        stops.append({"name": name, "count": count, "id": len(stops) + 1})

        if len(stops) > MAX_STOPS:
            return None, (f"Too many stops. Please enter at most {MAX_STOPS} "
                          "so the animation stays readable.")

    if len(stops) < MIN_STOPS:
        return None, "No stops found. Enter at least one line like `ARC, 17`."

    return stops, None


# ===========================================================================
# 2. RANDOM TEST DATA
# ===========================================================================
def random_stops_text(n, seed=None):
    """
    Build a text block of n random stops (for the 'Generate random stops' button).
    Some counts are deliberately repeated so the user can see how ties are handled.
    """
    rng = random.Random(seed)
    n = int(n)
    if n < MIN_STOPS:
        n = MIN_STOPS
    if n > MAX_STOPS:
        n = MAX_STOPS

    names = rng.sample(CAMPUS_STOPS, n)  # pick n different stop names
    lines = []
    previous_count = None
    for name in names:
        # ~20% chance of copying the previous count, to create ties
        if previous_count is not None and rng.random() < 0.2:
            count = previous_count
        else:
            count = rng.randint(0, 60)
        lines.append(f"{name}, {count}")
        previous_count = count
    return "\n".join(lines)


# ===========================================================================
# 3. MERGE SORT (descending by crowd_count), RECORDING EVERY STEP
# ===========================================================================
def _snapshot(stops):
    """Copy the list so later changes don't affect a recorded step."""
    copy = []
    for stop in stops:
        copy.append(dict(stop))
    return copy


def merge_sort_with_steps(stops):
    """
    Sort stops from MOST crowded to LEAST crowded using Merge Sort.

    Returns (sorted_stops, steps).
      steps is a list of dicts, one per animation frame. Each frame has:
        "array"   : full list of stops as it looks at this moment
        "kind"    : "start" | "split" | "compare" | "merged" | "done"
        "lo","hi" : the section of the list being worked on (hi is exclusive)
        "mid"     : where that section is split into left/right halves
        "compare" : (index_a, index_b) of the two stops being compared, or None
        "placed"  : how many stops in [lo, hi) are already in final merged order
        "message" : plain-English explanation shown to the user

    The input list is not changed.
    """
    work = _snapshot(stops)   # the list we sort (in place, section by section)
    steps = []

    steps.append({
        "array": _snapshot(work), "kind": "start",
        "lo": 0, "hi": len(work), "mid": None, "compare": None, "placed": 0,
        "message": (f"Starting list of {len(work)} stop(s), in the order you entered them. "
                    "Merge Sort will split it into halves, then merge the halves back "
                    "together in order (most crowded first)."),
    })

    _merge_sort(work, 0, len(work), steps)

    steps.append({
        "array": _snapshot(work), "kind": "done",
        "lo": 0, "hi": len(work), "mid": None, "compare": None, "placed": len(work),
        "message": "Done! Every stop is now ranked from most crowded to least crowded.",
    })
    return work, steps


def _merge_sort(work, lo, hi, steps):
    """
    Recursively sort work[lo:hi].

    DECOMPOSITION:
      - Base case: a section with 0 or 1 stops is already sorted.
      - Otherwise: split it into two halves, sort each half, then merge them.
    """
    size = hi - lo
    if size <= 1:
        return  # base case: nothing to sort

    mid = lo + size // 2  # split point

    steps.append({
        "array": _snapshot(work), "kind": "split",
        "lo": lo, "hi": hi, "mid": mid, "compare": None, "placed": 0,
        "message": (f"Split positions {lo + 1}–{hi} into a left half "
                    f"({lo + 1}–{mid}) and a right half ({mid + 1}–{hi})."),
    })

    _merge_sort(work, lo, mid, steps)   # sort left half
    _merge_sort(work, mid, hi, steps)   # sort right half
    _merge(work, lo, mid, hi, steps)    # merge the two sorted halves


def _merge(work, lo, mid, hi, steps):
    """
    Merge two already-sorted halves, work[lo:mid] and work[mid:hi],
    into one sorted section work[lo:hi] (descending by count).

    PATTERN: repeatedly compare the front stop of each half and move the
    more crowded one into the merged result. On a TIE we take the LEFT one,
    which keeps the original input order for equal counts (stability).
    """
    left = _snapshot(work[lo:mid])
    right = _snapshot(work[mid:hi])
    merged = []
    i = 0  # index of next stop in left
    j = 0  # index of next stop in right

    while i < len(left) and j < len(right):
        a = left[i]
        b = right[j]

        # What the user sees: the merged part, then what's left of each half.
        display_section = merged + left[i:] + right[j:]
        display = work[:lo] + display_section + work[hi:]
        pos_a = lo + len(merged)                       # front of left half
        pos_b = lo + len(merged) + (len(left) - i)     # front of right half

        if a["count"] >= b["count"]:
            chosen = a
            i += 1
            if a["count"] == b["count"]:
                reason = (f"{a['count']} = {b['count']} (a tie), so the LEFT one, "
                          f"**{a['name']}**, goes first to keep the original order.")
            else:
                reason = f"{a['count']} > {b['count']}, so **{a['name']}** goes next."
        else:
            chosen = b
            j += 1
            reason = f"{b['count']} > {a['count']}, so **{b['name']}** goes next."

        steps.append({
            "array": _snapshot(display), "kind": "compare",
            "lo": lo, "hi": hi, "mid": None,
            "compare": (pos_a, pos_b), "placed": len(merged),
            "message": (f"Compare **{a['name']}** ({a['count']}) with "
                        f"**{b['name']}** ({b['count']}): {reason}"),
        })
        merged.append(chosen)

    # One half ran out: the rest of the other half is already in order,
    # so copy it straight across (no more comparisons needed).
    while i < len(left):
        merged.append(left[i])
        i += 1
    while j < len(right):
        merged.append(right[j])
        j += 1

    # Write the merged result back into the working list
    k = 0
    while k < len(merged):
        work[lo + k] = merged[k]
        k += 1

    steps.append({
        "array": _snapshot(work), "kind": "merged",
        "lo": lo, "hi": hi, "mid": None, "compare": None, "placed": hi - lo,
        "message": (f"Merged positions {lo + 1}–{hi}. This section is now in order, "
                    "most crowded first."),
    })


def merge_sort(stops):
    """Convenience wrapper: just the sorted list, no steps."""
    sorted_stops, _ = merge_sort_with_steps(stops)
    return sorted_stops


# ===========================================================================
# 4. OUTPUT HELPERS (for the GUI)
# ===========================================================================
def ranking_rows(sorted_stops):
    """Rows for the ranking table: [rank, stop, crowd, original input line]."""
    rows = []
    rank = 1
    for stop in sorted_stops:
        rows.append([rank, stop["name"], stop["count"], stop["id"]])
        rank += 1
    return rows


def recommendation(sorted_stops):
    """Plain-English explanation of the result: where to send the extra shuttle."""
    if len(sorted_stops) == 0:
        return "No stops to rank."

    top = sorted_stops[0]
    if top["count"] == 0:
        return ("### 🟢 No extra shuttle needed\n"
                "Every stop has a crowd count of 0, so nobody is waiting.")

    # Collect every stop tied for first place
    tied = []
    for stop in sorted_stops:
        if stop["count"] == top["count"]:
            tied.append(stop)

    if len(tied) == 1:
        text = (f"### 🚌 Send the extra shuttle to **{top['name']}**\n"
                f"It has the biggest crowd: **{top['count']} people** waiting.")
        if len(sorted_stops) > 1:
            second = sorted_stops[1]
            text += (f"\n\nRunner-up: {second['name']} ({second['count']} people), "
                     f"{top['count'] - second['count']} fewer.")
        return text

    names = ", ".join(s["name"] for s in tied)
    return (f"### 🚌 Tie for most crowded ({top['count']} people each)\n"
            f"Stops: {names}.\n\n"
            f"Merge Sort is *stable*, so tied stops stay in the order you entered them. "
            f"Following that order, send the extra shuttle to **{top['name']}** first.")


# Colours used in the visualization (also shown in the legend)
COLOR_IDLE = "#d6d9de"      # not part of the current step
COLOR_LEFT = "#5b8def"      # left half of the section being worked on
COLOR_RIGHT = "#a873e8"     # right half
COLOR_COMPARE = "#f59e0b"   # the two stops being compared right now
COLOR_PLACED = "#22a06b"    # already in final merged order for this section
COLOR_TOP = "#e0b000"       # winner, shown on the final step


def render_step_html(step, step_number, total_steps, max_count):
    """Draw one animation frame as an HTML bar chart."""
    array = step["array"]
    lo = step["lo"]
    hi = step["hi"]
    kind = step["kind"]
    compare = step["compare"]
    if max_count <= 0:
        max_count = 1

    # Work out where the left/right halves are for this frame
    if kind == "split":
        split_at = step["mid"]
    elif kind == "compare":
        # In a compare frame the section is: [placed][rest of left][rest of right]
        split_at = compare[1]
    else:
        split_at = None

    rows_html = []
    index = 0
    for stop in array:
        # Pick a colour for this bar
        if kind == "done":
            color = COLOR_TOP if index == 0 and stop["count"] > 0 else COLOR_PLACED
        elif kind == "start":
            color = COLOR_LEFT
        elif index < lo or index >= hi:
            color = COLOR_IDLE
        elif kind == "merged":
            color = COLOR_PLACED
        elif compare is not None and (index == compare[0] or index == compare[1]):
            color = COLOR_COMPARE
        elif kind == "compare" and index < lo + step["placed"]:
            color = COLOR_PLACED
        elif split_at is not None and index >= split_at:
            color = COLOR_RIGHT
        else:
            color = COLOR_LEFT

        width = 100.0 * stop["count"] / max_count
        if stop["count"] > 0 and width < 2:
            width = 2  # keep tiny non-zero bars visible
        border = "3px solid #b45309" if color == COLOR_COMPARE else "1px solid rgba(0,0,0,0.08)"
        label = html.escape(stop["name"])
        crown = " 🚌" if kind == "done" and index == 0 and stop["count"] > 0 else ""

        rows_html.append(f"""
        <div style="display:flex;align-items:center;gap:8px;margin:3px 0;">
          <div style="width:26px;text-align:right;color:#555;font-size:12px;">{index + 1}</div>
          <div style="width:190px;min-width:110px;overflow:hidden;text-overflow:ellipsis;
                      white-space:nowrap;font-size:13px;color:#222;" title="{label}">{label}{crown}</div>
          <div style="flex:1;background:#f1f3f5;border-radius:4px;height:22px;position:relative;">
            <div style="width:{width:.1f}%;height:100%;background:{color};border-radius:4px;
                        border:{border};box-sizing:border-box;transition:width .3s;"></div>
          </div>
          <div style="width:38px;font-weight:600;font-size:13px;color:#222;">{stop['count']}</div>
        </div>""")
        index += 1

    def swatch(color, text):
        return (f'<span style="display:inline-flex;align-items:center;gap:4px;margin-right:12px;">'
                f'<span style="width:12px;height:12px;background:{color};border-radius:2px;'
                f'display:inline-block;"></span>{text}</span>')

    legend = (swatch(COLOR_LEFT, "left half") + swatch(COLOR_RIGHT, "right half")
              + swatch(COLOR_COMPARE, "being compared") + swatch(COLOR_PLACED, "in order")
              + swatch(COLOR_IDLE, "not in this step") + swatch(COLOR_TOP, "most crowded"))

    titles = {"start": "Start", "split": "Split", "compare": "Compare",
              "merged": "Merge complete", "done": "Finished"}
    message = html.escape(step["message"]).replace("**", "")  # plain text in the box

    return f"""
    <div style="background:#ffffff;color:#222;border:1px solid #e3e6ea;border-radius:10px;
                padding:14px 16px;font-family:system-ui,sans-serif;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;">
        <div style="font-size:16px;font-weight:700;">{titles.get(kind, kind)}</div>
        <div style="font-size:12px;color:#666;">Step {step_number + 1} of {total_steps}</div>
      </div>
      <div style="margin:8px 0 12px;padding:8px 10px;background:#f7f8fa;border-left:4px solid
                  {COLOR_COMPARE if kind == 'compare' else COLOR_LEFT};font-size:14px;">{message}</div>
      {''.join(rows_html)}
      <div style="margin-top:12px;font-size:12px;color:#444;">{legend}</div>
    </div>"""


def largest_count(stops):
    """Largest crowd count (used to scale the bars)."""
    biggest = 0
    for stop in stops:
        if stop["count"] > biggest:
            biggest = stop["count"]
    return biggest

"""
app.py
------
Shuttle Stop Crowd Ranking — a Gradio app that uses Merge Sort to rank
campus shuttle stops from most to least crowded, and animates every step.

Run locally:   python app.py   then open http://localhost:7860
On Render:     start command `python app.py` (it reads the PORT variable).

All sorting logic lives in shuttle_logic.py; this file only builds the GUI.
"""

import os
import time

import gradio as gr

from shuttle_logic import (
    MAX_STOPS,
    largest_count,
    merge_sort_with_steps,
    parse_stops,
    random_stops_text,
    ranking_rows,
    recommendation,
    render_step_html,
)

EXAMPLE_INPUT = """Stauffer Library, 42
ARC, 17
Union St & University Ave, 30
Goodes Hall, 8
West Campus, 30
Mitchell Hall, 25
KGH, 3"""

INSTRUCTIONS = f"""
# 🚌 Shuttle Stop Crowd Ranking (Merge Sort)

**Problem:** we have one extra shuttle. Which stop needs it most?
This app ranks the stops from **most to least crowded** using **Merge Sort**, and lets you watch every step.

**How to use it**
1. Type one stop per line as `stop_name, crowd_count` (whole numbers, 0–999, up to {MAX_STOPS} stops), or click **Generate random stops**.
2. Click **Rank stops**.
3. Use **◀ Prev / Next ▶**, drag the step slider, or press **▶ Play** to watch the sort.
"""

HOW_TO_READ = """
**Reading the animation:** Merge Sort keeps *splitting* the list in half until each piece has one stop,
then *merges* pieces back together. During a merge, the front stop of each half is compared
(🟧 orange outline) and the more crowded one moves into the 🟩 green "in order" part.
🟦 blue = left half, 🟪 purple = right half, grey = not involved in this step.
On a tie, the stop from the left half goes first, so tied stops keep the order you typed them in.
"""


# ---------------------------------------------------------------------------
# Event handlers
# ---------------------------------------------------------------------------
def on_generate(n):
    """'Generate random stops' button -> fill the text box with new data."""
    return random_stops_text(n)


def on_rank(text):
    """
    'Rank stops' button.
    Outputs: status message, visualization, step slider, steps state, ranking table.
    """
    stops, error = parse_stops(text)
    if error is not None:
        return (
            f"### ⚠️ Please fix your input\n{error}",
            "",
            gr.update(value=0, maximum=1, interactive=False),
            None,
            [],
        )

    sorted_stops, steps = merge_sort_with_steps(stops)
    scale = largest_count(stops)
    first_frame = render_step_html(steps[0], 0, len(steps), scale)
    state = {"steps": steps, "scale": scale}

    return (
        recommendation(sorted_stops),
        first_frame,
        gr.update(value=0, minimum=0, maximum=len(steps) - 1, step=1, interactive=True),
        state,
        ranking_rows(sorted_stops),
    )


def show_step(index, state):
    """Draw the animation frame for the chosen step number."""
    if state is None:
        return ""
    steps = state["steps"]
    index = int(index)
    if index < 0:
        index = 0
    if index > len(steps) - 1:
        index = len(steps) - 1
    return render_step_html(steps[index], index, len(steps), state["scale"])


def go_prev(index, state):
    if state is None:
        return 0
    return max(0, int(index) - 1)


def go_next(index, state):
    if state is None:
        return 0
    return min(len(state["steps"]) - 1, int(index) + 1)


def play(index, speed, state):
    """
    Animate from the current step to the end.
    This is a generator: Gradio updates the page each time we `yield`.
    """
    if state is None:
        yield gr.update(), ""
        return
    steps = state["steps"]
    start = int(index)
    if start >= len(steps) - 1:
        start = 0  # already at the end -> replay from the beginning
    i = start
    while i < len(steps):
        yield i, render_step_html(steps[i], i, len(steps), state["scale"])
        time.sleep(float(speed))
        i += 1


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
with gr.Blocks(title="Shuttle Stop Crowd Ranking") as demo:
    with gr.Row():
        gr.Markdown(INSTRUCTIONS)
        theme_btn = gr.Button("🌓 Light / Dark", scale=0, min_width=150)
    steps_state = gr.State(None)

    with gr.Row():
        with gr.Column(scale=1):
            stops_box = gr.Textbox(
                label="Shuttle stops (one per line:  stop_name, crowd_count)",
                value=EXAMPLE_INPUT,
                lines=10,
                placeholder="Stauffer Library, 42\nARC, 17",
            )
            with gr.Row():
                n_random = gr.Slider(2, MAX_STOPS, value=8, step=1, label="How many random stops?")
            with gr.Row():
                generate_btn = gr.Button("🎲 Generate random stops")
                rank_btn = gr.Button("Rank stops", variant="primary")
            result_md = gr.Markdown("Click **Rank stops** to see where the extra shuttle should go.")
            ranking_table = gr.Dataframe(
                headers=["Rank", "Stop", "People waiting", "Input line #"],
                label="Full ranking (most crowded first)",
                interactive=False,
            )

        with gr.Column(scale=2):
            viz = gr.HTML()
            step_slider = gr.Slider(0, 1, value=0, step=1, label="Step", interactive=False)
            with gr.Row():
                prev_btn = gr.Button("◀ Prev")
                play_btn = gr.Button("▶ Play")
                next_btn = gr.Button("Next ▶")
            speed = gr.Slider(0.1, 1.5, value=0.5, step=0.1, label="Seconds per step (for Play)")
            gr.Markdown(HOW_TO_READ)

    # Wire up the events
    generate_btn.click(on_generate, inputs=n_random, outputs=stops_box)
    rank_btn.click(
        on_rank,
        inputs=stops_box,
        outputs=[result_md, viz, step_slider, steps_state, ranking_table],
    )
    theme_btn.click(fn=None, js="() => { document.body.classList.toggle('dark'); }")
    step_slider.change(show_step, inputs=[step_slider, steps_state], outputs=viz)
    prev_btn.click(go_prev, inputs=[step_slider, steps_state], outputs=step_slider)
    next_btn.click(go_next, inputs=[step_slider, steps_state], outputs=step_slider)
    play_btn.click(play, inputs=[step_slider, speed, steps_state], outputs=[step_slider, viz])


if __name__ == "__main__":
    # Render provides the port in the PORT environment variable; 7860 is Gradio's default.
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))

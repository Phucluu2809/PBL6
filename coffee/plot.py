"""Render the raw and amplitude-normalized traces of four historical coffee trials."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .features import shape, trace
from .predict import read_trial


FOLDER = Path(__file__).resolve().parent
DATA = FOLDER.parent / "data"
DATES = ("2026-11-07", "2026-11-10", "2026-11-17", "2026-11-18")
COLORS = {"A3": "#00708A", "BME": "#A34822"}


def panel(draw, frame, points, xlim, ylim, label, color, font):
    x0, y0, width, height = frame
    left, top, right, bottom = x0 + 76, y0 + 30, x0 + width - 16, y0 + height - 36
    draw.text((left, y0), label, fill="#172D39", font=font)
    for fraction in (0, .5, 1):
        height_at = bottom - fraction * (bottom - top)
        value = ylim[0] + fraction * (ylim[1] - ylim[0])
        draw.line((left, height_at, right, height_at), fill="#DFE7EA")
        draw.text((x0 + 2, height_at - 10), f"{value:.3g}", fill="#425763", font=font)
    for val in range(xlim[0], xlim[1] + 1, 60):
        position = left + (val - xlim[0]) / (xlim[1] - xlim[0]) * (right - left)
        draw.line((position, top, position, bottom), fill="#DFE7EA")
        draw.text((position - 11, bottom + 3), str(val), fill="#425763", font=font)
    draw.line([(left + (t - xlim[0]) / (xlim[1] - xlim[0]) * (right - left),
                bottom - (v - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top)) for t, v in points
               if xlim[0] <= t <= xlim[1]], fill=color, width=3)


def main():
    entries = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))["trials"]
    trials = [next(entry for entry in entries if entry["day"] == day and entry["group"] == "coffee") for day in DATES]
    traces = {(index, label): trace(read_trial(DATA / entry["raw"]), label)
              for index, entry in enumerate(trials) for label in COLORS}
    normalized = {key: shape(data, key[1])[0] for key, data in traces.items()}
    shape_limit = max(abs(v) for series in normalized.values() for _, v in series) * 1.04
    raw_ranges = {}
    for label in COLORS:
        values = [v for i in range(len(trials)) for _, v in (*traces[i, label].baseline, *traces[i, label].exposure)]
        low, high = min(values), max(values)
        margin = (high - low) * .04
        raw_ranges[label] = low - margin, high + margin
    image = Image.new("RGB", (1600, 1020), "#FAFCFD")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=17)
    title = ImageFont.load_default(size=31)
    draw.text((28, 18), "Coffee-only examples across four recording days", font=title, fill="#172D39")
    draw.text((28, 63), "First named coffee trial per day. Negative time is BASELINE. Exposure begins at 0 s.",
              font=font, fill="#425763")
    for i, entry in enumerate(trials):
        x = 22 + i * 394
        draw.text((x + 75, 102), f"{entry['day']} | {entry['uuid'][:8]}", font=font, fill="#172D39")
        for row, label in enumerate(COLORS):
            data = traces[i, label]
            raw = tuple((t - 60, v) for t, v in data.baseline) + data.exposure
            panel(draw, (x, 142 + row * 210, 383, 200), raw, (-60, 120), raw_ranges[label],
                  f"{label} raw ({'V' if label == 'A3' else 'ohm'})", COLORS[label], font)
            panel(draw, (x, 562 + row * 210, 383, 200), normalized[i, label], (0, 120), (-shape_limit, shape_limit),
                  f"{label} normalized exposure", COLORS[label], font)
    draw.text((28, 985), "Normalization: signed exposure response / max(P95(abs(response)), 3 x baseline noise).",
              font=font, fill="#425763")
    image.save(FOLDER / "traces.png")


if __name__ == "__main__":
    main()

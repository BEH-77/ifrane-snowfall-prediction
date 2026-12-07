"""Generate monochrome-legible vector figures from saved analysis results."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Circle, Drawing, Group, Line, PolyLine, Rect, String
from reportlab.lib.colors import Color, HexColor, white

from .features import FEATURE_LABELS


INK = HexColor("#18232d")
GRID = HexColor("#d6dce0")
GREY = HexColor("#53616c")
BLUE = HexColor("#173e6f")
ORANGE = HexColor("#985024")
TEAL = HexColor("#28736d")
PALE = HexColor("#dbe7f0")
WIDTH = 249
STYLE = {
    "logistic": (BLUE, None), "forest": (ORANGE, [4, 2]),
    "monthly": (TEAL, [2, 2]), "persistence": (GREY, [5, 2, 1, 2]),
}


def label(drawing, x, y, value, size=8, anchor="start", color=INK, bold=False):
    drawing.add(String(x, y, str(value), fontName="Helvetica-Bold" if bold else "Helvetica",
                       fontSize=size, textAnchor=anchor, fillColor=color))


class Axes:
    def __init__(self, drawing, xlim, ylim, xticks, yticks, xlabel, ylabel,
                 left=37, bottom=25, right=243, top=None):
        self.d = drawing
        self.xlim, self.ylim = xlim, ylim
        self.left, self.bottom, self.right = left, bottom, right
        self.top = drawing.height - 18 if top is None else top
        label(drawing, left, self.top + 6, ylabel, size=8, bold=True)
        label(drawing, (left + right) / 2, 2, xlabel, anchor="middle")
        for value, tick in yticks:
            _, y = self.xy(xlim[0], value)
            drawing.add(Line(left, y, right, y, strokeColor=GRID, strokeWidth=.45))
            label(drawing, left - 4, y - 2.6, tick, anchor="end", size=7.6)
        for value, tick in xticks:
            x, _ = self.xy(value, ylim[0])
            drawing.add(Line(x, bottom, x, bottom - 3, strokeColor=INK, strokeWidth=.45))
            label(drawing, x, bottom - 12, tick, anchor="middle", size=7.6)
        drawing.add(Line(left, bottom, right, bottom, strokeColor=INK, strokeWidth=.6))
        drawing.add(Line(left, bottom, left, self.top, strokeColor=INK, strokeWidth=.6))

    def xy(self, x, y):
        ax, bx = self.xlim
        ay, by = self.ylim
        return (self.left + (x - ax) / (bx - ax) * (self.right - self.left),
                self.bottom + (y - ay) / (by - ay) * (self.top - self.bottom))

    def path(self, x, y, color=BLUE, dash=None, width=1.35):
        points = [self.xy(a, b) for a, b in zip(x, y)]
        self.d.add(PolyLine(points, strokeColor=color, strokeDashArray=dash, strokeWidth=width))

    def points(self, x, y, color=BLUE, radius=2):
        for a, b in zip(x, y):
            px, py = self.xy(a, b)
            self.d.add(Circle(px, py, radius, fillColor=color, strokeColor=None))

    def bar(self, left, right, height, color=PALE):
        x1, y1 = self.xy(left, self.ylim[0])
        x2, y2 = self.xy(right, height)
        self.d.add(Rect(x1, y1, x2 - x1, y2 - y1, fillColor=color, strokeColor=BLUE, strokeWidth=.45))


def ticks(values, digits=0):
    return [(a, f"{a:.{digits}f}") for a in values]


def legend(drawing, items, x, y, step=11):
    for name, color, dash in items:
        drawing.add(Line(x, y + 2.4, x + 14, y + 2.4, strokeColor=color,
                         strokeDashArray=dash, strokeWidth=1.45))
        label(drawing, x + 18, y, name, size=7.5)
        y -= step


def monthly_plot(frame):
    d = Drawing(WIDTH, 116)
    month = list(range(1, 13))
    ax = Axes(d, (.4, 12.6), (0, 27), list(zip(month, frame["month"])), ticks(range(0, 26, 5)),
              "Calendar month", "Snowfall days (%)")
    for x, p in zip(month, 100 * frame["rate"]):
        ax.bar(x - .33, x + .33, p)
    return d


def bernoulli_plot(prior):
    d = Drawing(WIDTH, 110)
    ax = Axes(d, (-.5, 1.5), (0, 1), [(0, "No snowfall"), (1, "Snowfall")],
              ticks(np.linspace(0, 1, 6), 1), "Modeled daily outcome", "Empirical probability")
    for x, height in enumerate((1 - prior, prior)):
        ax.bar(x - .27, x + .27, height)
        px, py = ax.xy(x, height)
        label(d, px, py + 3, f"{height:.1%}", anchor="middle", size=7.3)
    return d


def conditional_plot(frame, prior):
    d = Drawing(WIDTH, 126)
    rates = [prior, *frame["rate"].iloc[:4]]
    names = ["All days", "Cold", "Humid", "Wet-bulb", "Cold + humid"]
    ax = Axes(d, (-.5, 4.5), (0, 100), list(enumerate(names)), ticks(range(0, 101, 20)),
              "Historical same-day condition", "Snowfall days (%)")
    for x, rate in enumerate(rates):
        ax.bar(x - .29, x + .29, 100 * rate)
        px, py = ax.xy(x, 100 * rate)
        label(d, px, py + 3, f"{rate:.1%}", anchor="middle", size=7.1)
    return d


def correlation_ranking(frame):
    d = Drawing(WIDTH, 160)
    ranked = frame["S"].drop(index="S").sort_values(key=np.abs, ascending=True)
    ax = Axes(d, (-.6, .6), (-1, len(ranked)), ticks([-.6, -.3, 0, .3, .6], 1), [],
              "Pearson correlation with snowfall label", "", left=60, right=236)
    x0, _ = ax.xy(0, 0)
    d.add(Line(x0, ax.bottom, x0, ax.top, strokeColor=GREY, strokeWidth=.5))
    for i, (name, value) in enumerate(ranked.items()):
        x1, y = ax.xy(value, i)
        d.add(Rect(min(x0, x1), y - 3, abs(x0 - x1), 6,
                   fillColor=BLUE if value > 0 else ORANGE, strokeColor=None))
        label(d, 55, y - 2.5, name, anchor="end", size=7.8)
    return d


def workflow_plot():
    d = Drawing(WIDTH, 149)
    rows = [
        ("Open-Meteo hourly archive", 124, 75, 144),
        ("GMT daily weather and labels", 100, 75, 144),
        ("Historical statistics", 73, 10, 106),
        ("Past-only lagged inputs", 73, 151, 166),
        ("Station and event checks", 49, 10, 106),
        ("Train and select", 49, 151, 166),
        ("Held-out predictions", 25, 151, 166),
        ("Scores and Monte Carlo", 1, 151, 166),
    ]
    for title, y, x, w in rows:
        width = min(w, 97) if x == 151 else w
        d.add(Rect(x, y, width, 17, fillColor=PALE, strokeColor=BLUE, strokeWidth=.55))
        label(d, x + width / 2, y + 5.2, title, anchor="middle", size=7.65)
    for x, top, low in [(147, 124, 117), (63, 73, 66), (199, 73, 66), (199, 49, 42), (199, 25, 18)]:
        d.add(Line(x, top, x, low, strokeColor=GREY, strokeWidth=.65))
    d.add(PolyLine([(147, 100), (147, 95), (63, 95), (63, 90)], strokeColor=GREY, strokeWidth=.65))
    d.add(PolyLine([(147, 95), (199, 95), (199, 90)], strokeColor=GREY, strokeWidth=.65))
    return d


def temperature_plots(daily):
    data = daily["Tmean"].to_numpy()
    edges = np.linspace(-7, 31, 25)
    heights, _ = np.histogram(data, bins=edges, density=True)
    mean, sd = data.mean(), data.std(ddof=1)
    x = np.linspace(-7, 31, 180)
    d = Drawing(WIDTH, 123)
    xt = ticks([-5, 0, 5, 10, 15, 20, 25, 30])
    ax = Axes(d, (-7, 31), (0, .065), xt, ticks([0, .02, .04, .06], 2),
              "Daily mean temperature (°C)", "Density (per °C)")
    for a, b, height in zip(edges[:-1], edges[1:], heights):
        ax.bar(a, b, height)
    ax.path(x, np.exp(-((x - mean) / sd) ** 2 / 2) / (np.sqrt(2 * np.pi) * sd), ORANGE, [4, 2])
    legend(d, [("Normal reference", ORANGE, [4, 2])], 155, 104)
    e = Drawing(WIDTH, 123)
    ax = Axes(e, (-7, 31), (0, 1), xt, ticks([0, .25, .5, .75, 1], 2),
              "Daily mean temperature (°C)", "Cumulative proportion")
    step = np.sort(data)
    ax.path(np.r_[-7, step, 31], np.r_[0, np.arange(1, len(step) + 1) / len(step), 1])
    ax.points([0, 5, 10], [(data <= value).mean() for value in [0, 5, 10]], ORANGE)
    return d, e


def heatmap(frame):
    d = Drawing(WIDTH, 185)
    keys = frame.columns.tolist()
    side = 12.1
    left, bottom = 40, 14
    for i, name in enumerate(keys):
        y = bottom + (len(keys) - i - 1) * side
        label(d, left - 4, y + 3.2, name, anchor="end", size=7.2)
        for j, value in enumerate(frame.iloc[i]):
            x = left + j * side
            alpha = abs(value)
            rgb = np.array((.17, .34, .56) if value >= 0 else (.70, .35, .16))
            fill = Color(*(1 - (1 - rgb) * alpha))
            d.add(Rect(x, y, side, side, fillColor=fill, strokeColor=white, strokeWidth=.3))
        heading = Group()
        heading.translate(left + i * side + 4, bottom + len(keys) * side + 3)
        heading.rotate(55)
        label(heading, 0, 0, name, size=7.2)
        d.add(heading)
    for j, (col, name) in enumerate([(ORANGE, "−1"), (white, "0"), (BLUE, "+1")]):
        y = 81 - 16 * j
        d.add(Rect(190, y, 9, 9, fillColor=col, strokeColor=GRID, strokeWidth=.5))
        label(d, 203, y + 1, name, size=8)
    return d


def station_plot(frame):
    d = Drawing(WIDTH, 137)
    ax = Axes(d, (-3, 30), (-3, 30), ticks(range(0, 26, 5)), ticks(range(0, 26, 5)),
              "Station air temperature (°C)", "Grid air temperature (°C)")
    ax.path([-3, 30], [-3, 30], GREY, [3, 2], .7)
    x, y = frame["temp"], frame["temperature_2m"]
    if x.min() < -3 or x.max() > 30 or y.min() < -3 or y.max() > 30:
        raise ValueError("Station plot limits must cover all data")
    ax.points(x, y, TEAL, .63)
    return d


def score_curves(curves, kind, prevalence):
    d = Drawing(WIDTH, 163)
    ax = Axes(d, (0, 1), (0, 1.02), ticks(np.linspace(0, 1, 6), 1),
              ticks(np.linspace(0, 1, 6), 1), "Recall" if kind == "pr" else "False-positive rate",
              "Precision" if kind == "pr" else "True-positive rate")
    reference = [prevalence, prevalence] if kind == "pr" else [0, 1]
    ax.path([0, 1], reference, GREY, [1, 2], .7)
    for name, (color, dash) in STYLE.items():
        point = curves[name][kind]
        if kind == "pr":
            # Step convention matches AP: at each recall jump use precision at its higher recall.
            x, y = np.array(point["x"])[::-1], np.array(point["y"])[::-1]
            ax.path(np.repeat(x, 2)[:-1], np.repeat(y, 2)[1:], color, dash)
        else:
            ax.path(point["x"], point["y"], color, dash)
    names = ["Logistic regression", "Random forest", "Monthly rate", "Persistence"]
    legend(d, [(name, *style) for name, style in zip(names, STYLE.values())],
           139 if kind == "roc" else 139, 72 if kind == "roc" else 137)
    return d


def reliability_plot(frame):
    d = Drawing(WIDTH, 151)
    ax = Axes(d, (0, 1), (0, 1), ticks(np.linspace(0, 1, 6), 1),
              ticks(np.linspace(0, 1, 6), 1), "Mean predicted probability", "Modeled event frequency")
    ax.path([0, 1], [0, 1], GREY, [1, 2], .75)
    for m in ("logistic", "forest", "monthly"):
        rows = frame.loc[frame["model"].eq(m)]
        color, dash = STYLE[m]
        ax.path(rows["mean_p"], rows["event_rate"], color, dash)
        ax.points(rows["mean_p"], rows["event_rate"], color, 2)
    legend(d, [(name, *STYLE[key]) for key, name in
               (("logistic", "Logistic regression"), ("forest", "Random forest"), ("monthly", "Monthly rate"))],
           137, 53)
    return d


def confusion_plot(frame):
    names = ["No snowfall", "Historical rate", "Monthly rate", "Persistence", "Logistic regression", "Random forest"]
    d = Drawing(WIDTH, 205)
    for i, (row, name) in enumerate(zip(frame.itertuples(), names)):
        x, y = 8 + (i % 2) * 125, 148 - (i // 2) * 65
        label(d, x + 52, y + 46, name, size=8.4, bold=True, anchor="middle")
        for j, number in enumerate((row.tn, row.fp, row.fn, row.tp)):
            left = x + 16 + (j % 2) * 36
            bottom = y + (1 - j // 2) * 19
            d.add(Rect(left, bottom, 36, 19, fillColor=PALE if j in (0, 3) else white,
                       strokeColor=GREY, strokeWidth=.45))
            label(d, left + 18, bottom + 6, number, anchor="middle", size=9)
        label(d, x + 12, y + 24, "0", anchor="end", size=7.4)
        label(d, x + 12, y + 5, "1", anchor="end", size=7.4)
        label(d, x + 34, y - 9, "0", anchor="middle", size=7.4)
        label(d, x + 70, y - 9, "1", anchor="middle", size=7.4)
    return d


def importance_plot(frame):
    d = Drawing(WIDTH, 174)
    selected = frame.iloc[:9][::-1]
    values = selected["brier_increase"]
    scale = max(.001, np.ceil(values.abs().max() * 1000) / 1000)
    x_min = -scale / 3
    if values.min() < x_min:
        x_min = values.min() * 1.1
    ax = Axes(d, (x_min, scale), (-1, len(values)), ticks([0, .5 * scale, scale], 4), [],
              "Increase in validation Brier score", "", left=137, right=234)
    x0, _ = ax.xy(0, 0)
    for i, (name, val) in enumerate(zip(selected["feature"], values)):
        x1, y = ax.xy(val, i)
        d.add(Rect(min(x0, x1), y - 3, abs(x0 - x1), 6, fillColor=BLUE, strokeColor=None))
        label(d, 133, y - 2.5, FEATURE_LABELS[name], anchor="end", size=7.6)
    return d


def winter_plot(frame):
    d = Drawing(WIDTH, 152)
    dates = pd.to_datetime(frame["date"], utc=True)
    frame = frame.loc[dates.between("2026-01-01", "2026-02-28")]
    x = np.arange(len(frame))
    tick_labels = [(0, "Jan 1"), (14, "Jan 15"), (31, "Feb 1"), (45, "Feb 15"), (58, "Feb 28")]
    ax = Axes(d, (0, 58), (-.09, 1), tick_labels, ticks(np.linspace(0, 1, 6), 1),
              "Target date (2026, GMT)", "Next-day snowfall probability", right=234)
    for model in ("logistic", "forest"):
        ax.path(x, frame[model], *STYLE[model])
    for day in x[frame["S"].eq(1).to_numpy()]:
        ax.path([day, day], [-.079, -.015], INK, width=1.05)
    legend(d, [("Logistic regression", *STYLE["logistic"]), ("Random forest", *STYLE["forest"])], 119, 128)
    return d


def simulation_plot(draws, summary):
    d = Drawing(WIDTH, 158)
    x0 = min(int(draws.min()), summary["modeled_count"]) - 1
    x1 = max(int(draws.max()), summary["modeled_count"]) + 1
    edges = np.arange(x0 - .5, x1 + 1.5)
    hist, _ = np.histogram(draws, bins=edges)
    step = max(100, int(np.ceil(hist.max() / 500) * 100))
    top = step * 5
    xt = np.arange(np.ceil(x0 / 10) * 10, x1 + 1, 10)
    ax = Axes(d, (x0 - .5, x1 + .5), (0, top), ticks(xt), ticks(np.arange(0, top + 1, step)),
              "Snowfall days in a replicate", "Simulations")
    for a, b, h in zip(edges[:-1], edges[1:], hist):
        if h:
            ax.bar(a, b, h, BLUE if summary["lower"] <= (a + b) / 2 <= summary["upper"] else PALE)
    ax.path([summary["modeled_count"]] * 2, [0, top], ORANGE, [4, 2], 1.3)
    legend(d, [("Modeled test count", ORANGE, [4, 2])], 147, 133)
    return d


def drawings(output, *, include_station=True):
    root = Path(output)
    tables, metrics = root / "results" / "tables", root / "results" / "metrics"
    daily = pd.read_csv(root / "data" / "processed" / "daily.csv")
    density, ecdf = temperature_plots(daily)
    pred = pd.read_csv(metrics / "test_predictions.csv")
    points = json.loads((metrics / "curves.json").read_text())
    corr = pd.read_csv(tables / "correlation.csv", index_col=0)
    plots = {
        "monthly_frequency": monthly_plot(pd.read_csv(tables / "monthly_frequency.csv")),
        "temperature_density": density, "temperature_ecdf": ecdf,
        "correlation": heatmap(corr),
        "historical_bernoulli": bernoulli_plot(daily["S"].mean()),
        "historical_conditions": conditional_plot(pd.read_csv(tables / "conditional.csv"), daily["S"].mean()),
        "historical_correlation_rank": correlation_ranking(corr),
        "analysis_workflow": workflow_plot(),
        "precision_recall": score_curves(points, "pr", pred["S"].mean()),
        "roc": score_curves(points, "roc", pred["S"].mean()),
        "reliability": reliability_plot(pd.read_csv(metrics / "reliability.csv")),
        "confusion_matrices": confusion_plot(pd.read_csv(metrics / "test_metrics.csv")),
        "feature_importance": importance_plot(pd.read_csv(tables / "forest_permutation.csv")),
        "winter_probabilities": winter_plot(pred),
        "monte_carlo": simulation_plot(
            pd.read_csv(metrics / "monte_carlo_draws.csv")["simulated_snowfall_days"],
            json.loads((metrics / "monte_carlo.json").read_text()),
        ),
    }
    if include_station:
        plots["station_temperature"] = station_plot(pd.read_csv(tables / "station_hourly_pairs.csv").dropna())
    return plots


def save_figures(output, *, include_station=True):
    folder = Path(output) / "results" / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    for name, drawing in drawings(output, include_station=include_station).items():
        renderPDF.drawToFile(drawing, str(folder / f"{name}.pdf"), showBoundary=False)

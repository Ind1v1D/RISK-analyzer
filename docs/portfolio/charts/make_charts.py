import sys
"""Generate presentation charts (light + *_dark) into this folder.

Run: python make_charts.py   (needs matplotlib)
Output: 1600x900 px PNGs (figsize 8x4.5, dpi 200).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent

# ---------------------------------------------------------------- live data
# Sprint 4 burnup: edit the daily completed-card counts and re-run.
# Use None for days with no data yet (shown as "pending").
S4_SCOPE = 25
S4_DAILY_COMPLETED = {
    "Mon 30.11": 6,
    "Tue 01.12": 6,
    "Wed 02.12": None,
    "Thu 03.12": None,
    "Fri 04.12": None,
}

# ------------------------------------------------------------------ themes
THEMES = {
    "light": dict(suffix="", bg="#ffffff", text="#1f2328", sub="#6b6f76",
                  grid="#e3e5e8", main="#1d5b94", ideal="#8c8f94",
                  red="#a3261c", amber="#865100", green="#2d6930",
                  second="#7fa8cf",
                  tint=("#dcefdc", "#faebc8", "#f6d2ce")),
    "dark": dict(suffix="_dark", bg="#161a20", text="#e8eaed", sub="#9aa0a8",
                 grid="#2a313b", main="#86b4e3", ideal="#8c8f94",
                 red="#f2877e", amber="#e3b04b", green="#6fc274",
                 second="#5c8fc0",
                 tint=("#1f3a27", "#4a3a16", "#4a2220")),
    # black-and-white theme for the APA-style Portfolio (Times-compatible serif font)
    # deck: light colours, no built-in title/subtitle (the slide title carries the message), larger type
    "deck": dict(suffix="_deck", bg="#ffffff", text="#1f2328", sub="#6b6f76",
                 grid="#e3e5e8", main="#1d5b94", ideal="#8c8f94",
                 red="#a3261c", amber="#865100", green="#2d6930",
                 second="#7fa8cf",
                 tint=("#dcefdc", "#faebc8", "#f6d2ce"), notitle=True),
    "apa": dict(suffix="_apa", bg="#ffffff", text="#000000", sub="#333333",
                grid="#d9d9d9", main="#000000", ideal="#7a7a7a",
                red="#000000", amber="#5a5a5a", green="#3a3a3a",
                second="#9e9e9e",
                tint=("#f4f4f4", "#dedede", "#bdbdbd"), serif=True),
}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "axes.titlesize": 14, "axes.labelsize": 11,
    "xtick.labelsize": 9, "ytick.labelsize": 9,
})


def new_fig(t, title, subtitle, n=1, ratios=None, grid=True):
    plt.rcParams["font.family"] = "serif" if t.get("serif") else "sans-serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "Liberation Serif", "DejaVu Serif"]
    big = bool(t.get("notitle"))
    plt.rcParams.update({"xtick.labelsize": 11 if big else 9, "ytick.labelsize": 11 if big else 9,
                         "axes.labelsize": 13 if big else 11, "axes.titlesize": 14})
    fig = plt.figure(figsize=(8, 4.5), dpi=200, facecolor=t["bg"])
    gs = fig.add_gridspec(1, n, left=0.09, right=0.96, bottom=0.17, top=0.93 if big else 0.78,
                          wspace=0.28, width_ratios=ratios)
    axes = [fig.add_subplot(gs[0, i]) for i in range(n)]
    if not big:
        fig.text(0.04, 0.945, title, fontsize=14, fontweight=600, color=t["text"],
                 va="center")
        fig.text(0.04, 0.885, subtitle, fontsize=9, color=t["sub"], va="center")
    for ax in axes:
        style(ax, t, grid)
    return fig, axes


def style(ax, t, grid=True):
    ax.set_facecolor(t["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(t["sub"])
    ax.tick_params(colors=t["text"], length=3)
    ax.xaxis.label.set_color(t["text"])
    ax.yaxis.label.set_color(t["text"])
    if grid:
        ax.grid(axis="y", color=t["grid"], linewidth=0.8)
        ax.set_axisbelow(True)


def save(fig, name, t):
    fig.savefig(OUT / f"{name}{t['suffix']}.png", dpi=200,
                facecolor=t["bg"])
    plt.close(fig)


# ---------------------------------------------------------------- charts
def burndown_s1(t):
    fig, (ax,) = new_fig(t, "Sprint 1 burndown (19.10–30.10)",
                         "Source: SIS 8–9 Daily Performance Report; 52 h, 16 tasks")
    x = list(range(11))
    ideal = [52, 46.8, 41.6, 36.4, 31.2, 26, 20.8, 15.6, 10.4, 5.2, 0]
    planned = [52, 52, 49, 44, 35, 32, 27, 20, 9, 0, 0]
    actual = [52, 52, 49, 44, 41, 35, 32, 27, 20, 9, 3]
    ax.plot(x, ideal, "--", color=t["ideal"], lw=1.6)
    ax.plot(x, planned, ":", color=t["sub"], lw=1.6)
    ax.plot(x, actual, "-o", color=t["main"], lw=2.4, ms=4.5)
    days = ["Mon 19.10", "Tue 20.10", "Wed 21.10", "Thu 22.10", "Fri 23.10",
            "Mon 26.10", "Tue 27.10", "Wed 28.10", "Thu 29.10", "Fri 30.10"]
    ax.set_xticks(x)
    ax.set_xticklabels(["Start"] + [f"D{i+1}\n{d}" for i, d in enumerate(days)],
                       fontsize=6.5)
    ax.set_ylabel("Remaining work, h")
    ax.set_ylim(0, 58)
    ax.set_xlim(-0.3, 10.9)
    ax.text(2.6, 30.5, "Ideal", color=t["ideal"], fontsize=9, rotation=-18)
    ax.text(4.0, 9, "Planned by deadlines (dotted)", color=t["sub"], fontsize=9)
    ax.text(0.45, 55, "Actual", color=t["main"], fontsize=9, fontweight=600)
    # gap bracket at D6
    ax.annotate("", xy=(6, 32), xytext=(6, 20.8),
                arrowprops=dict(arrowstyle="<->", color=t["red"], lw=1.3))
    ax.text(6.15, 41, "+11 h behind ideal:\nprompt task 2.2\none day late",
            color=t["red"], fontsize=8, va="center", ha="left")
    ax.plot([6.0, 6.5], [32, 38.0], color=t["red"], lw=0.8)
    ax.annotate("3 h carried over (4.3)", xy=(10, 3), xytext=(9.4, 26),
                color=t["amber"], fontsize=8.5, fontweight=600, ha="center",
                arrowprops=dict(arrowstyle="-", color=t["amber"], lw=0.9))
    save(fig, "burndown-s1", t)


def burndown_s2(t):
    fig, (ax,) = new_fig(
        t, "Sprint 2 burndown (02.11–13.11), reconstructed",
        "Source: ClickUp close dates + board snapshots 09.11 / 10.11 (SIS 12). "
        "Scope changed on 09.11 (CR-01)")
    x = list(range(10))
    labels = ["02.11", "03.11", "04.11", "05.11", "06.11", "09.11", "10.11",
              "11.11", "12.11", "13.11"]
    scope = [32] * 5 + [44] * 5
    actual = [32, 32, 32, 32, 32, 12, 0, 0, 0, 0]
    ideal = [32 - 32 * i / 9 for i in x]
    ax.plot(x, ideal, "--", color=t["ideal"], lw=1.6)
    ax.step(x, scope, where="post", color=t["amber"], lw=1.6)
    ax.plot(x[:5], actual[:5], ":", color=t["main"], lw=2.4)
    ax.plot(x[4:], actual[4:], "-o", color=t["main"], lw=2.4, ms=4.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlabel("Working day")
    ax.set_ylabel("Remaining work, h")
    ax.set_ylim(0, 52)
    ax.set_xlim(-0.3, 9.4)
    ax.text(0.0, 47, "CR-01 approved: 32 → 44 h", color=t["amber"],
            fontsize=8.5, fontweight=600)
    ax.annotate("", xy=(4.5, 41.5), xytext=(4.5, 33.5),
                arrowprops=dict(arrowstyle="-", color=t["amber"], lw=0.0))
    ax.text(6.6, 41.5, "scope 44 h", color=t["amber"], fontsize=8.5,
            va="bottom")
    ax.text(0.0, 34.2, "Scope 32 h", color=t["amber"], fontsize=8.5)
    ax.text(1.3, 33.8, "no card closed (work in progress;\ndaily data not recorded)",
            color=t["main"], fontsize=8.5, va="bottom")
    ax.text(5.3, 17.5, "Ideal (original 32 h)", color=t["ideal"], fontsize=8.5)
    ax.text(4.35, 21, "Actual", color=t["main"], fontsize=9, fontweight=600, ha="right")
    ax.annotate("Board done 10.11:\n3 working days unused", xy=(6, 0),
                xytext=(7.0, 8.2), color=t["green"], fontsize=8.5,
                fontweight=600, ha="left",
                arrowprops=dict(arrowstyle="->", color=t["green"], lw=1))
    save(fig, "burndown-s2", t)


def burnup_s4(t):
    fig, (ax,) = new_fig(
        t, "Sprint 4 burnup (30.11–04.12), live board",
        "Source: ClickUp list 'Sprint 4' (25 cards); days 3–5 pending")
    days = list(S4_DAILY_COMPLETED)
    x = list(range(len(days)))
    ax.axhline(S4_SCOPE, color=t["ideal"], ls="--", lw=1.6)
    ax.text(len(days) - 0.6, S4_SCOPE + 0.6, f"Scope: {S4_SCOPE} cards",
            color=t["ideal"], fontsize=9, ha="right")
    kx = [i for i, d in enumerate(days) if S4_DAILY_COMPLETED[d] is not None]
    ky = [S4_DAILY_COMPLETED[days[i]] for i in kx]
    ax.plot(kx, ky, "-o", color=t["main"], lw=2.4, ms=6)
    for i, v in zip(kx, ky):
        ax.text(i, v + 1.0, str(v), ha="center", fontsize=10,
                color=t["main"], fontweight=600)
    for i, d in enumerate(days):
        if S4_DAILY_COMPLETED[d] is None:
            ax.text(i, S4_SCOPE * 0.28, "pending", ha="center", fontsize=9,
                    color=t["sub"], style="italic")
            ax.axvspan(i - 0.5, i + 0.5, color=t["grid"], alpha=0.45, lw=0)
    ax.set_xticks(x)
    ax.set_xticklabels(days)
    ax.set_xlim(-0.5, len(days) - 0.5)
    ax.set_ylim(0, S4_SCOPE + 5)
    ax.set_ylabel("Cards completed (cumulative)")
    ax.text(0.5, 12.5, "Completed cards", color=t["main"], fontsize=9,
            fontweight=600, ha="center")
    save(fig, "burnup-s4", t)


def velocity(t):
    fig, (a1, a2) = new_fig(
        t, "Velocity and estimate accuracy",
        "Source: SIS 8–9, SIS 12, SIS 13. Sprint 3 measured on 24.11 (partial)",
        n=2, ratios=[3, 2])
    names = ["Sprint 1", "Sprint 2", "Sprint 3", "Sprint 4"]
    vals = [11, 11, 13]
    a1.bar(range(3), vals, color=t["main"], width=0.6)
    for i, (v, s) in enumerate(zip(vals, ["11", "11", "≈13"])):
        a1.text(i, v + 0.3, s, ha="center", fontsize=11, fontweight=600,
                color=t["text"])
    a1.text(3, 0.4, "pending", ha="center", va="bottom", color=t["sub"],
            fontsize=10, style="italic")
    a1.set_xlim(-0.6, 3.6)
    a1.set_xticks(range(4))
    a1.set_xticklabels(names)
    a1.set_ylabel("Velocity, story points")
    a1.set_ylim(0, 16)
    a1.set_title("Velocity", fontsize=10, color=t["text"], loc="left")

    a2.bar([0, 1], [28, 9], color=[t["amber"], t["green"]], width=0.55)
    for i, v in enumerate([28, 9]):
        a2.text(i, v + 0.8, f"{v} %", ha="center", fontsize=11,
                fontweight=600, color=t["text"])
    a2.set_xticks([0, 1])
    a2.set_xticklabels(["Sprint 2", "Sprint 3"])
    a2.set_ylabel("Estimate error, %")
    a2.set_ylim(0, 36)
    a2.set_title("Estimate error", fontsize=10, color=t["text"], loc="left")
    save(fig, "velocity", t)


def workload_s2(t):
    fig, (ax,) = new_fig(
        t, "Sprint 2 workload: plan vs actual (capacity 13.2 h each)",
        "Source: SIS 12. 22.5 h of course work was not on the board",
        grid=False)
    ax.get_gridspec().update(left=0.19)
    box = dict(fc=t["bg"], ec="none", pad=1.5)
    ax.grid(axis="x", color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    members = ["Makhambet Y.", "Kopbergen A.", "Dinmukhamed Z.",
               "Altynbek M.", "Manarbekuly A."]
    plan = [9, 9, 9, 9, 8]
    actual = [8.5, 14, 9, 12, 10.5]
    util = [64, 106, 68, 91, 80]
    h = 0.36
    y = list(range(5))
    ax.barh([i - h / 2 for i in y], plan, height=h, color=t["ideal"])
    cols = [t["red"] if u > 100 else t["main"] for u in util]
    ax.barh([i + h / 2 for i in y], actual, height=h, color=cols)
    for i in y:
        ax.text(plan[i] + 0.15, i - h / 2, f"{plan[i]:g} h", va="center",
                fontsize=8.5, color=t["sub"], bbox=box, zorder=5)
        c = t["red"] if util[i] > 100 else t["text"]
        lab = f"{actual[i]:g} h · {util[i]} %"
        if actual[i] < 13.2 and actual[i] + 3.6 > 13.1:
            ax.text(actual[i] - 0.2, i + h / 2, lab, va="center", ha="right",
                    fontsize=9, fontweight=600, color=t["bg"], zorder=5)
        else:
            ax.text(actual[i] + 0.15, i + h / 2, lab, va="center",
                    fontsize=9, fontweight=600, color=c, bbox=box, zorder=5)
    ax.axvline(13.2, color=t["text"], ls="--", lw=1.2)
    ax.text(13.35, -0.62, "capacity 13.2 h", fontsize=9, color=t["text"],
            va="center")
    ax.set_yticks(y)
    ax.set_yticklabels(members)
    ax.invert_yaxis()
    ax.set_ylim(4.6, -0.9)
    ax.set_xlim(0, 19.5)
    ax.set_xlabel("Hours")
    ax.text(18.4, 4.0, "plan", color=t["ideal"], fontsize=9, ha="right",
            fontweight=600)
    ax.text(18.4, 4.35, "actual", color=t["main"], fontsize=9, ha="right",
            fontweight=600)
    save(fig, "workload-s2", t)


def profit_forecast(t):
    fig, (a1, a2) = new_fig(
        t, "12-month profit forecast (base case)",
        "Source: SIS 6–7 Profit Forecast (xlsx). AI cost assumption "
        "40 KZT/analysis; measured ≈4 KZT", n=2)
    rev = [124700, 249400, 399040, 583610, 768180, 967700, 1167220, 1366740,
           1566260, 1765780, 1965300, 2164820]
    cost = [644106, 674211, 710738, 753534, 798332, 845701, 893070, 940439,
            987807, 1035176, 1082545, 1129914]
    cum = [-1200000, -1719406, -2144217, -2455915, -2625839, -2655991,
           -2533992, -2259842, -1833541, -1255088, -524484, 358271, 1393177]
    m = list(range(1, 13))
    k = lambda v: [i / 1000 for i in v]
    a1.plot(m, k(rev), "-o", color=t["main"], lw=2.2, ms=3.5)
    a1.plot(m, k(cost), "--", color=t["ideal"], lw=1.8)
    a1.set_xticks(m)
    a1.set_xlabel("Month")
    a1.set_ylabel("k KZT per month")
    a1.set_title("Revenue vs total costs", fontsize=10, color=t["text"],
                 loc="left")
    a1.text(8.6, 1250, "Revenue", color=t["main"], fontsize=9,
            fontweight=600, rotation=34)
    a1.text(1.2, 890, "Total costs", color=t["ideal"], fontsize=9,
            fontweight=600)
    a1.axvline(6, color=t["green"], lw=1.0, ls=":")
    a1.annotate("first profitable\nmonth: 6", xy=(6, 906), xytext=(6.3, 250),
                color=t["green"], fontsize=8.5, fontweight=600,
                arrowprops=dict(arrowstyle="->", color=t["green"], lw=1))

    mm = list(range(0, 13))
    cols = [t["red"] if v < 0 else t["green"] for v in cum]
    a2.bar(mm, k(cum), color=cols, width=0.7)
    a2.axhline(0, color=t["text"], lw=0.8)
    a2.set_xticks(mm)
    a2.set_xlabel("Month")
    a2.set_ylabel("k KZT")
    a2.set_title("Cumulative profit (Month 0: −1,200,000)", fontsize=10,
                 color=t["text"], loc="left")
    a2.set_ylim(-3300, 2300)
    a2.annotate("payback:\nmonth 11", xy=(11, 358), xytext=(7.2, 1300),
                color=t["green"], fontsize=8.5, fontweight=600, ha="center",
                arrowprops=dict(arrowstyle="->", color=t["green"], lw=1))
    a2.text(5, -2655.991 - 120, "−2,656", ha="center", va="top", fontsize=8,
            color=t["red"])
    a2.text(12, 1393 + 60, "1,393", ha="center", va="bottom", fontsize=8,
            color=t["green"])
    save(fig, "profit-forecast", t)


def risk_matrix(t):
    fig, (ax,) = new_fig(
        t, "Risk matrix (probability × impact)",
        "Source: Risk Register (document 7). R3 (AI provider) occurred "
        "30.11 → INC-01", grid=False)
    fig.subplots_adjust(left=0.2, right=0.8)
    risks = {
        (4, 1): ["R12"],
        (3, 2): ["R7", "R11", "R14", "R15"],
        (3, 3): ["R4", "R5", "R6", "R8"],
        (3, 4): ["R2", "R3", "R9"],
        (2, 3): ["R10", "R13", "R16"],
        (2, 4): ["R1"],
    }
    for p in range(1, 5):
        for i in range(1, 5):
            s = p * i
            c = t["tint"][0] if s <= 4 else t["tint"][1] if s <= 8 else t["tint"][2]
            ax.add_patch(Rectangle((i - 0.5, p - 0.5), 1, 1, fc=c,
                                   ec=t["bg"], lw=2.5))
            ax.text(i + 0.43, p - 0.43, str(s), ha="right", va="bottom",
                    fontsize=7, color=t["sub"])
            ids = risks.get((p, i))
            if not ids:
                continue
            rows = [ids[j:j + 2] for j in range(0, len(ids), 2)]
            n = len(rows)
            for r, row in enumerate(rows):
                yy = p + (n - 1) / 2 * 0.28 - r * 0.28 - 0.02
                for j, rid in enumerate(row):
                    xx = i + (0 if len(row) == 1 else (-0.2 if j == 0 else 0.2))
                    hot = rid == "R3"
                    ax.text(xx, yy, rid, ha="center", va="center",
                            fontsize=10, fontweight=700 if hot else 500,
                            color=t["red"] if hot else t["text"])
    ax.set_xlim(0.5, 4.5)
    ax.set_ylim(0.5, 4.5)
    ax.set_xticks(range(1, 5))
    ax.set_yticks(range(1, 5))
    ax.set_xlabel("Impact (I)")
    ax.set_ylabel("Probability (P)")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    save(fig, "risk-matrix", t)


def tests_growth(t):
    fig, (ax,) = new_fig(t, "Automated tests by sprint",
                         "Source: test runs in PR descriptions")
    w = 0.36
    sprints = ["Sprint 2", "Sprint 3", "Sprint 4"]
    be = [29, 172, 455]
    fe = [None, 7, 42]
    be_lab = ["29", "172", "455 (06.12, PRs #7–#10)"]
    fe_lab = [None, "7", "42"]
    for i in range(3):
        ax.bar(i - w / 2, be[i], w, color=t["main"])
        ax.text(i - w / 2, be[i] + 6, be_lab[i], ha="center", fontsize=8.5,
                fontweight=600, color=t["text"])
        if fe[i] is not None:
            ax.bar(i + w / 2, fe[i], w, color=t["second"])
            ax.text(i + w / 2 + (0.09 if i == 2 else 0), fe[i] + 6,
                    fe_lab[i], ha="center", va="bottom", fontsize=8.5, fontweight=600,
                    color=t["text"])
    ax.set_xticks(range(3))
    ax.set_xticklabels(sprints)
    ax.set_ylabel("Number of tests")
    ax.set_ylim(0, 520)
    ax.set_xlim(-0.6, 2.75)
    ax.text(0.5, 330, "Backend", color=t["main"], fontsize=10,
            fontweight=600, ha="center")
    ax.text(0.5, 300, "Frontend", color=t["second"], fontsize=10,
            fontweight=600, ha="center")
    save(fig, "tests-growth", t)


if __name__ == "__main__":
    for theme in (THEMES[k] for k in (sys.argv[1:] or THEMES)):
        for fn in (burndown_s1, burndown_s2, burnup_s4, velocity, workload_s2,
                   profit_forecast, risk_matrix, tests_growth):
            fn(theme)
    print("done")

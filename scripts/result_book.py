"""Create the printable study pages and CSV tables from public study records."""


import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

INK = "#142F48"
TEAL = "#007766"
NAVY = "#2265A6"
ORANGE = "#C15A22"
SLATE = "#4F6375"
PAL = [ORANGE, NAVY, TEAL]
LABELS = ["Cyclic 120", "Bagging 120", "Bagging 90"]
ORDER = ["Cyclic", "Bagging", "Selected"]
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9AABB7",
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": SLATE,
        "ytick.color": SLATE,
        "axes.titleweight": "bold",
        "axes.titlepad": 9,
    }
)


def page(i, section, title, subtitle, caption):
    fig = plt.figure(figsize=(11.69, 8.27))
    fig.text(
        0.053,
        0.946,
        f"FLMAIDS     /     {section.upper()}",
        color=TEAL,
        weight="bold",
        size=10,
    )
    fig.text(
        0.948,
        0.946,
        f"CERT r4.2      •      {i:02d} / 05",
        ha="right",
        color=SLATE,
        size=10,
    )
    fig.text(0.052, 0.883, title, weight="bold", size=21)
    fig.text(0.054, 0.842, subtitle, color=SLATE, size=11)
    fig.add_artist(
        Rectangle(
            (0.054, 0.076), 0.894, 0.002, transform=fig.transFigure, color="#AEC3D0"
        )
    )
    fig.text(0.054, 0.038, caption, size=9, color=SLATE)
    return fig

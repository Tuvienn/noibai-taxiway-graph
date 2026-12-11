#!/usr/bin/env python3
"""Render a static overview map from the normalized VVNB spatial dataset."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data/processed/vvnb_spatial_normalized_20261211_v2.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs/maps/vvnb_spatial_overview_20261211_v1.png"

ROI_BBOX = {
    "min_lon": 105.7764978,
    "min_lat": 21.2092357,
    "max_lon": 105.8280179,
    "max_lat": 21.229406,
}


def geometry_xy(geometry: dict) -> tuple[list[float], list[float]]:
    coords = geometry["coordinates"]
    if geometry["type"] == "Point":
        return [coords[0]], [coords[1]]
    if geometry["type"] == "LineString":
        return [p[0] for p in coords], [p[1] for p in coords]
    if geometry["type"] == "Polygon":
        ring = coords[0]
        return [p[0] for p in ring], [p[1] for p in ring]
    return [], []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    elements = payload["elements"]
    args.output.parent.mkdir(parents=True, exist_ok=True)

    styles = {
        "taxiway": {"color": "#1f5f8b", "linewidth": 1.4, "alpha": 0.95},
        "runway": {"color": "#202020", "linewidth": 4.8, "alpha": 0.9},
        "apron": {"facecolor": "#d9b77a", "edgecolor": "#a1773e", "alpha": 0.35},
    }
    counts = {"taxiway": 0, "runway": 0, "apron": 0, "holding_position": 0, "parking_position": 0}

    fig, ax = plt.subplots(figsize=(14, 10), dpi=180)
    for element in elements:
        layer = element.get("layer")
        geometry = element.get("geometry_epsg4326")
        if layer not in counts or not geometry:
            continue
        xs, ys = geometry_xy(geometry)
        if not xs:
            continue
        counts[layer] += 1
        disused = element.get("operational_status") == "disused_candidate"
        if layer in {"taxiway", "runway"}:
            style = styles[layer]
            ax.plot(
                xs,
                ys,
                color="#8a8a8a" if disused else style["color"],
                linewidth=style["linewidth"],
                alpha=0.55 if disused else style["alpha"],
                linestyle="--" if disused else "-",
                zorder=3 if layer == "taxiway" else 2,
            )
        elif layer == "apron":
            if geometry["type"] == "Polygon":
                ax.fill(xs, ys, zorder=1, **styles[layer])
                ax.plot(xs, ys, color=styles[layer]["edgecolor"], linewidth=0.7, alpha=0.7, zorder=1)
            else:
                ax.plot(xs, ys, color=styles[layer]["edgecolor"], linewidth=2.0, alpha=0.8, zorder=1)
        elif layer == "holding_position":
            ax.scatter(xs, ys, marker="^", s=22, color="#c23b22", edgecolor="white", linewidth=0.35, zorder=5)
        elif layer == "parking_position":
            ax.scatter(xs, ys, marker=".", s=18, color="#7b4ab5", alpha=0.85, zorder=4)

    roi = mpatches.Rectangle(
        (ROI_BBOX["min_lon"], ROI_BBOX["min_lat"]),
        ROI_BBOX["max_lon"] - ROI_BBOX["min_lon"],
        ROI_BBOX["max_lat"] - ROI_BBOX["min_lat"],
        fill=False,
        edgecolor="#7a3db8",
        linewidth=1.5,
        linestyle=(0, (5, 3)),
        zorder=6,
    )
    ax.add_patch(roi)

    handles = [
        mlines.Line2D([], [], color=styles["taxiway"]["color"], linewidth=2, label=f"Taxiway ({counts['taxiway']})"),
        mlines.Line2D([], [], color=styles["runway"]["color"], linewidth=4, label=f"Runway ({counts['runway']})"),
        mpatches.Patch(facecolor=styles["apron"]["facecolor"], edgecolor=styles["apron"]["edgecolor"], alpha=0.5, label=f"Apron ({counts['apron']})"),
        mlines.Line2D([], [], marker="^", color="w", markerfacecolor="#c23b22", markersize=7, label=f"Holding ({counts['holding_position']})"),
        mlines.Line2D([], [], marker=".", color="#7b4ab5", linestyle="None", markersize=8, label=f"Parking ({counts['parking_position']})"),
        mlines.Line2D([], [], color="#7a3db8", linewidth=1.5, linestyle=(0, (5, 3)), label="Technical ROI bbox (audit)"),
    ]
    ax.legend(handles=handles, loc="upper right", frameon=True, framealpha=0.94)
    ax.set_title("VVNB Spatial Overview — normalized OSM layers", fontsize=16, pad=12)
    ax.set_xlabel("Longitude (EPSG:4326)")
    ax.set_ylabel("Latitude (EPSG:4326)")
    ax.set_xlim(ROI_BBOX["min_lon"], ROI_BBOX["max_lon"])
    ax.set_ylim(ROI_BBOX["min_lat"], ROI_BBOX["max_lat"])
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.22)
    ax.text(
        0.01,
        0.01,
        "Technical ROI bbox is for audit; feature selection uses exact OSM aerodrome area. "
        "Operational Study ROI is provisional and class-based.",
        transform=ax.transAxes,
        fontsize=8.5,
        color="#444444",
        bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 3},
    )
    fig.tight_layout()
    fig.savefig(args.output, bbox_inches="tight")
    plt.close(fig)
    print(json.dumps({"output": str(args.output), "counts": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()

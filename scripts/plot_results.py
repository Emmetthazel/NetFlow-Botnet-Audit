"""Graphiques tires uniquement du JSON d'evaluation."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE = "#1f4e79"
RUST = "#b85c38"
GREEN = "#2f6f4e"
SLATE = "#5c6b73"


def _pct(value):
    if value is None:
        return 0.0
    return 100 * value


def _f1_or_zero(block: dict) -> float:
    value = block.get("f1")
    return 0.0 if value is None else 100 * value


def write_figures(results: list[dict], summary: dict, folder: Path) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    written.append(_host_metrics(results, folder / "host_metrics.png"))
    written.append(_host_errors(results, folder / "host_errors.png"))
    written.append(_c2_metrics(results, folder / "c2_metrics.png"))
    written.append(_rule_f1(results, folder / "rules_host_f1.png"))
    written.append(_sensitivity_beacon(results, folder / "sensitivity_beacon.png"))
    written.append(_sensitivity_thresholds(results, folder / "sensitivity_thresholds.png"))
    return written


def _host_metrics(results: list[dict], path: Path) -> str:
    names = [item["malware"] for item in results]
    host = [item["host_confusion"] for item in results]
    precision = [_pct(block["precision"]) for block in host]
    recall = [_pct(block["recall"]) for block in host]
    f1 = [_f1_or_zero(block) for block in host]
    specificity = [_pct(block["specificity"]) for block in host]
    _grouped_bars(
        path,
        names,
        [
            (precision, "Precision", BLUE),
            (recall, "Rappel", GREEN),
            (f1, "F1", RUST),
            (specificity, "Specificite", SLATE),
        ],
        "Hotes internes (%)",
        "Evaluation au niveau hote",
    )
    return str(path)


def _host_errors(results: list[dict], path: Path) -> str:
    names = [item["malware"] for item in results]
    fp = [item["host_confusion"]["fp"] for item in results]
    fn = [item["host_confusion"]["fn"] for item in results]
    _grouped_bars(
        path,
        names,
        [(fp, "Faux positifs", RUST), (fn, "Faux negatifs", BLUE)],
        "Nombre d'hotes",
        "Erreurs de detection des hotes",
    )
    return str(path)


def _c2_metrics(results: list[dict], path: Path) -> str:
    names = [item["malware"] for item in results]
    blocks = [item["c2_confusion"] for item in results]
    _grouped_bars(
        path,
        names,
        [
            ([_pct(block["precision"]) for block in blocks], "Precision", BLUE),
            ([_pct(block["recall"]) for block in blocks], "Rappel", GREEN),
            ([_f1_or_zero(block) for block in blocks], "F1", RUST),
        ],
        "Canaux (hote, destination) en %",
        "Identification des canaux C2 (beacon et canal dedie)",
        annotate=True,
    )
    return str(path)


def _rule_f1(results: list[dict], path: Path) -> str:
    names = [item["malware"] for item in results]
    order = [
        ("beacon", "Beacon"),
        ("canal_dedie", "Canal dedie"),
        ("pair_a_pair", "Pair-a-pair"),
        ("flood_icmp", "Flood ICMP"),
        ("scan", "Scan"),
    ]
    series = []
    colors = [BLUE, GREEN, RUST, SLATE, "#8a6a2f"]
    for (key, label), color in zip(order, colors):
        values = [_f1_or_zero(item["rules"][key]["host"]) for item in results]
        series.append((values, label, color))
    _grouped_bars(path, names, series, "F1 hote (%)", "F1 de chaque regle sur les hotes")
    return str(path)


def _sensitivity_beacon(results: list[dict], path: Path) -> str:
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    for item in results:
        points = item["sensitivity"]["beacon_cv"]
        xs = [point["cv_max"] for point in points]
        ys = [_f1_or_zero(point["c2_channel"]) for point in points]
        ax.plot(xs, ys, marker="o", label=item["malware"])
    ax.axvline(0.40, color=SLATE, linestyle="--", linewidth=1, label="Seuil actuel 0,40")
    ax.set_xlabel("Seuil maximal du coefficient de variation")
    ax.set_ylabel("F1 des canaux C2 (%)")
    ax.set_title("Sensibilite du beacon : F1 C2 selon le seuil de variation")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return str(path)


def _sensitivity_thresholds(results: list[dict], path: Path) -> str:
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.4))
    panels = [
        ("icmp_min_flows", "min_flows", "Flood ICMP : seuil de flux", "Flux ICMP minimum"),
        ("p2p_min_peers", "min_peers", "Pair-a-pair : seuil de pairs", "Pairs minimum"),
        ("dedicated_web_min_flows", "web_min_flows", "Canal dedie web : seuil de flux", "Flux web minimum"),
    ]
    for ax, (family, field, title, xlabel) in zip(axes, panels):
        for item in results:
            points = item["sensitivity"][family]
            xs = [point[field] for point in points]
            ys = [_f1_or_zero(point["host"]) for point in points]
            ax.plot(xs, ys, marker="o", label=item["malware"])
        ax.set_title(title, fontsize=10)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("F1 hote (%)")
        ax.set_ylim(bottom=0)
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Sensibilite des seuils, autres conditions inchangees", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return str(path)


def _grouped_bars(
    path: Path,
    categories: list[str],
    series: list[tuple],
    ylabel: str,
    title: str,
    annotate: bool = False,
) -> None:
    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    count = len(categories)
    width = 0.8 / max(len(series), 1)
    positions = list(range(count))
    for index, (values, label, color) in enumerate(series):
        offset = (index - (len(series) - 1) / 2) * width
        xs = [position + offset for position in positions]
        bars = ax.bar(xs, values, width=width * 0.92, label=label, color=color)
        if annotate:
            for bar, value in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height(),
                    f"{value:.1f}" if value >= 1 else f"{value:.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=7,
                )
    ax.set_xticks(positions)
    ax.set_xticklabels(categories)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(frameon=False)
    if annotate:
        highest = max(max(values) for values, _label, _color in series)
        ax.set_ylim(0, max(highest * 1.18, 1))
    else:
        ax.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)

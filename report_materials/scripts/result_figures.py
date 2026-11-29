import csv
import json
import math
import os
import re
import textwrap
from collections import defaultdict

import duckdb
import networkx as nx
import numpy as np
import yaml

from material_utils import MATERIALS, ROOT, save_figure, write_table

os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "data/matplotlib"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch


PROJECT = MATERIALS / "reproduction/local/run/project"
SCRIPT = "report_materials/scripts/result_figures.py"
plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans", "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "enron-group-21"})


def table(name):
    with (MATERIALS / "tables" / (name + ".csv")).open(newline="") as handle:
        return list(csv.DictReader(handle))


def funnel():
    rows = table("pipeline_funnel")
    figure, axis = plt.subplots(figsize=(8, 5.3))
    y = list(range(len(rows)))
    colors = ["#467eaa" if row["unit"] in ("emails", "JSON email files") else "#8b6eaa" for row in rows]
    axis.barh(y, [int(row["count"]) for row in rows], color=colors, height=0.6)
    units = {"normalized-subject groups": "normalized subjects", "group representatives": "representative emails", "reviewed representatives": "saved checklist replay", "selected email references": "email references"}
    axis.set_yticks(y, [row["step"] + "\n" + units.get(row["unit"], row["unit"]) for row in rows], fontsize=10)
    axis.invert_yaxis()
    axis.set_xscale("log")
    axis.set_xlim(0.8, max(int(row["count"]) for row in rows) * 5)
    axis.set_xlabel("Count (logarithmic scale; units shown for each row)")
    for index, row in enumerate(rows):
        count = int(row["count"])
        axis.text(count * 1.12, index, f"{count:,}", va="center", fontsize=10.5)
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="x", alpha=0.2)
    axis.set_axisbelow(True)
    figure.tight_layout()
    alignment = json.loads((MATERIALS / "reproduction/review_alignment.json").read_text())
    qualifier = "Saved judgments are replayed for the last two rows. All candidate IDs and qualifying ranks match; changed ranks among rejected rows do not affect selection." if alignment["selection_replay_supported"] else "Checklist and final-selection transitions are omitted because saved review inputs cannot support the current selection."
    save_figure(figure, "figure02_pipeline_funnel", "Counts queried from the reproduced database and dataset manifest. Blue rows count email records and purple rows count normalized-subject representatives. Stage 4 flags rows rather than deleting them. " + qualifier + " Corpus reduction is not measured human workload reduction.",
                ["report_materials/tables/pipeline_funnel.csv", "report_materials/reproduction/dataset.json", "report_materials/reproduction/review_alignment.json"], SCRIPT)
    plt.close(figure)


def network():
    config = yaml.safe_load((ROOT / "config/scope.yaml").read_text())
    with duckdb.connect(str(PROJECT / "data/enron.duckdb"), read_only=True) as connection:
        seed_rows = connection.execute("SELECT a.address, m.role, m.expand, a.mailbox FROM seed_address a JOIN seed_mailbox m USING(mailbox)").fetchall()
        seed_addresses = {row[0] for row in seed_rows}
        expansion = {row[0] for row in seed_rows if row[2]}
        people = {row[0]: (row[1], row[2]) for row in connection.execute("SELECT address, kind, weight FROM people").fetchall()}
        rows = connection.execute("""
            SELECT sender, recipient, count(*)
            FROM (SELECT sender, unnest(recipients) AS recipient FROM emails WHERE date_ok AND sender IS NOT NULL)
            WHERE sender IN (SELECT unnest(?)) OR recipient IN (SELECT unnest(?))
            GROUP BY sender, recipient
        """, [sorted(expansion), sorted(expansion)]).fetchall()
    weights = defaultdict(int)
    for sender, recipient, count in rows:
        if recipient and sender != recipient:
            weights[tuple(sorted((sender, recipient)))] += count
    graph = nx.Graph()
    for (left, right), count in sorted(weights.items()):
        graph.add_edge(left, right, weight=count)
    excluded = [re.compile(pattern, re.I) for pattern in config["exclude_address_regex"]]
    admitted = {}
    for seed in sorted(expansion):
        if seed not in graph:
            continue
        for other, attributes in graph[seed].items():
            count = attributes["weight"]
            if count >= config["min_messages"] and other not in seed_addresses and not any(pattern.search(other) for pattern in excluded):
                admitted[other] = max(count, admitted.get(other, 0))
    stored_neighbors = {address: value[1] for address, value in people.items() if value[0] == "neighbor"}
    if admitted != stored_neighbors or seed_addresses != {address for address, value in people.items() if value[0] == "seed"}:
        raise ValueError("Reconstructed participant set or neighbor weights differ from Stage 2 people table")
    strongest = sorted(admitted, key=lambda address: (-admitted[address], address))[:10]
    displayed_nodes = sorted(seed_addresses | set(strongest))
    displayed = nx.Graph()
    displayed.add_nodes_from(displayed_nodes)
    for (left, right), count in sorted(weights.items()):
        if left in displayed and right in displayed:
            displayed.add_edge(left, right, weight=count)
    roles = {address: role for address, role, expand, mailbox in sorted(seed_rows)}
    colors = {"trading": "#467eaa", "scheduling": "#cc8d3c", "legal": "#8b6eaa", "regulatory": "#6b9762", "neighbor": "#c7cbd0"}
    ordered_seeds = sorted(seed_addresses, key=lambda node: (roles[node], node))
    positions = {node: (0, y) for node, y in zip(ordered_seeds, np.linspace(1, -1, len(ordered_seeds)))}
    positions.update({node: (1.3, y) for node, y in zip(strongest, np.linspace(1, -1, len(strongest)))})
    figure, axis = plt.subplots(figsize=(8.8, 7.2))
    largest_edge = max(nx.get_edge_attributes(displayed, "weight").values())
    for left, right, attributes in displayed.edges(data=True):
        width = 0.35 + 1.8 * math.log1p(attributes["weight"]) / math.log1p(largest_edge)
        start, end = positions[left], positions[right]
        curve = 0
        if left in seed_addresses and right in seed_addresses:
            start, end = sorted((start, end), key=lambda point: -point[1])
            curve = 0.3
        axis.add_patch(FancyArrowPatch(start, end, arrowstyle="-", connectionstyle=f"arc3,rad={curve}",
                                      linewidth=width, color="#9ba5ae", alpha=0.45))
    node_sizes = {node: 100 + 28 * math.log1p(displayed.degree(node, weight="weight")) for node in displayed}
    for group, shape in [(sorted(expansion), "o"), (sorted(seed_addresses - expansion), "s"), (strongest, "^")]:
        nx.draw_networkx_nodes(displayed, positions, ax=axis, nodelist=group, node_shape=shape,
                               node_color=[colors.get(roles.get(node, "neighbor"), colors["neighbor"]) for node in group],
                               node_size=[node_sizes[node] for node in group], edgecolors="white", linewidths=1)
    for node, (x, y) in positions.items():
        axis.text(x - 0.065 if node in seed_addresses else x + 0.065, y, node.split("@")[0],
                  ha="right" if node in seed_addresses else "left", va="center", fontsize=10.5,
                  bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 0.5})
    handles = [Line2D([], [], marker="o", color="white", markerfacecolor=color, markersize=8, label=role.capitalize()) for role, color in colors.items() if role != "neighbor"]
    handles += [Line2D([], [], marker="s", color="#777777", linestyle="none", label="Seed, no expansion"),
                Line2D([], [], marker="^", color="#777777", linestyle="none", label="Expanded neighbor")]
    axis.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.03), ncol=3, frameon=False, fontsize=10)
    axis.set(xlim=(-1.1, 2.45), ylim=(-1.1, 1.1))
    axis.axis("off")
    figure.tight_layout()
    summary = {"underlying_nodes": graph.number_of_nodes(), "underlying_edges": graph.number_of_edges(),
               "admitted_seeds": len(seed_addresses), "admitted_neighbors": len(admitted),
               "displayed_nodes": displayed.number_of_nodes(), "displayed_edges": displayed.number_of_edges(),
               "participant_set_and_neighbor_weights_match": True,
               "selection": "All inferred seed addresses plus ten admitted neighbors with greatest maximum edge weight to an expansion seed; ties by address. Induced edges from the Stage 2 ego graph.",
               "graph_source": "emails with date_ok; no investigation-window restriction, matching src/s2_scope.py:60-105",
               "layout": "Deterministic two columns: seeds sorted by configured role/address; neighbors ordered by descending strongest-seed weight then address. Seed-to-seed edges curve left. No random procedure.",
               "random_seed": "not applicable (deterministic layout)",
               "node_sizes": "100 + 28*log(1 + displayed weighted degree)",
               "edge_widths": "0.35 + 1.8*log(1+messages)/log(1+largest displayed edge)",
               "labels": "Address local parts; nodes represent addresses, not identity-resolved people",
               "displayed_addresses": displayed_nodes}
    (MATERIALS / "reproduction/network.json").write_text(json.dumps(summary, indent=2) + "\n")
    write_table("network_summary", [{"measurement": key, "value": value, "status": "Reconstructed from reproduced database"} for key, value in summary.items() if not isinstance(value, list)])
    save_figure(figure, "figure03_communication_network", f"Stage 2 communication ego graph reconstructed from date-plausible emails. Its {graph.number_of_nodes():,} nodes and {graph.number_of_edges():,} undirected edges yield an exactly matching admitted participant set and neighbor weights. Displayed: {displayed.number_of_nodes()} addresses and {displayed.number_of_edges()} edges, selected by the rule in network.json. Colors show configured seed roles; circles allow expansion, squares do not, and triangles are admitted neighbors. Widths encode message counts and sizes encode displayed weighted degree logarithmically. Communication is not a wrongdoing label.",
                ["Isolated DuckDB emails, seed_address, seed_mailbox, people", "config/scope.yaml", "src/s2_scope.py:60-105", "report_materials/reproduction/network.json"], SCRIPT)
    plt.close(figure)


def score_components():
    rows = table("candidate_score_components")[:6]
    names = ["weighted_lexical", "weighted_semantic", "weighted_classifier", "concealment_bonus", "seed_bonus", "crisis_period_bonus"]
    colors = ["#467eaa", "#79ada6", "#8b6eaa", "#ce9864", "#a9bb69", "#d5bb85"]
    labels = ["Lexical", "Semantic", "Classifier", "Concealment", "Seed association", "2000/2001 date"]
    figure, axis = plt.subplots(figsize=(8, 5.2))
    left = np.zeros(len(rows))
    y = np.arange(len(rows))
    for name, color, label in zip(names, colors, labels):
        values = np.array([float(row[name]) for row in rows])
        axis.barh(y, values, left=left, color=color, label=label, height=0.65)
        left += values
    axis.set_yticks(y, [textwrap.fill(f"#{row['rank']}  " + row["subject"], 28) for row in rows], fontsize=10.5)
    axis.invert_yaxis()
    axis.set_xlim(0, max(left) * 1.18)
    for index, row in enumerate(rows):
        axis.text(left[index] + 0.01, index, f"{float(row['composite_score']):.3f}", va="center", fontsize=10)
    axis.set_xlabel("Composite ranking score (weighted sum)")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=10)
    figure.tight_layout()
    save_figure(figure, "figure04_candidate_score_components", "Weighted contributions for the six highest-ranked reproduced candidates. Lexical points are clipped at eight and normalized before weighting; concealment counts only with positive retained lexical points. All 50 candidate component sums were checked against stored composite scores. Scores are ranking values, not calibrated probabilities of wrongdoing.",
                ["report_materials/tables/candidate_score_components.csv", "config/weights.yaml", "src/rank.py:19-36", "src/s5_rank.py:42-50"], SCRIPT)
    plt.close(figure)


def labels():
    rows = table("training_label_distribution")
    figure, axis = plt.subplots(figsize=(7.2, 3.2))
    left = np.zeros(len(rows))
    for key, label, color in [("positive", "Positive", "#467eaa"), ("negative", "Negative", "#c8cdd2"), ("blank", "Unlabeled", "#e7c994")]:
        values = np.array([int(row[key]) for row in rows])
        axis.barh(range(len(rows)), values, left=left, color=color, label=label, height=0.58)
        for index, value in enumerate(values):
            if value >= 3:
                axis.text(left[index] + value / 2, index, str(value), ha="center", va="center", fontsize=10)
        left += values
    axis.set_yticks(range(len(rows)), [row["sample"].capitalize() for row in rows])
    axis.invert_yaxis()
    axis.set_xlabel("Saved annotation records")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=3, frameon=False)
    figure.tight_layout()
    save_figure(figure, "figure06_saved_training_labels", "Distribution in the committed training CSV by sampling source. These are saved annotations, not newly generated labels or independent ground truth. The blank row is the Fatboy benchmark; all positive labels occur in the lexical sample.",
                ["labels/labels.csv", "report_materials/tables/training_label_distribution.csv"], SCRIPT)
    plt.close(figure)


def runtimes():
    records = json.loads((MATERIALS / "reproduction/stages.json").read_text())
    rows = [row for row in records if row["exit_code"] == 0]
    figure, axis = plt.subplots(figsize=(7, 3.7))
    axis.barh(range(len(rows)), [row["seconds"] for row in rows], color="#467eaa", height=0.62)
    axis.set_yticks(range(len(rows)), [row["stage"].upper() for row in rows])
    axis.invert_yaxis()
    axis.set_xscale("log")
    for index, row in enumerate(rows):
        axis.text(row["seconds"] * 1.12, index, f"{row['seconds']:.2f} s", va="center", fontsize=10)
    axis.set_xlim(min(row["seconds"] for row in rows) * 0.5, max(row["seconds"] for row in rows) * 4)
    axis.set_xlabel("Observed wall-clock seconds (logarithmic scale)")
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    save_figure(figure, "figure07_execution_times", "One observed successful invocation per executed stage on the recorded Intel Mac environment. Model download and environment setup are excluded; Stage 3 begins without a semantic score cache. Failed attempts remain in the execution table. These are observations, not a controlled hardware benchmark.",
                ["report_materials/reproduction/stages.json", "report_materials/reproduction/environment.json"], SCRIPT)
    plt.close(figure)


if __name__ == "__main__":
    funnel()
    network()
    score_components()
    labels()
    runtimes()

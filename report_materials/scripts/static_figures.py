import os
import re
import subprocess
from pathlib import Path

from material_utils import MATERIALS, ROOT, save_figure

os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "data/matplotlib"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch


BLUE = "#e8f0f8"
GREEN = "#e7f3e8"
EDGE = "#385975"
plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans", "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "enron-group-21"})


def box(axis, x, y, width, height, text, color=BLUE, size=11):
    axis.add_patch(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0.04,rounding_size=0.06", facecolor=color, edgecolor=EDGE, linewidth=1))
    axis.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=size)


def arrow(axis, start, end, dashed=False, color=EDGE, curved=0):
    axis.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, linewidth=1.1,
                                  color=color, linestyle="--" if dashed else "-", connectionstyle=f"arc3,rad={curved}"))


def pipeline():
    filenames = ["s1_prepare", "s2_scope", "s3_score", "s4_lookalike", "s5_rank", "s6_review"]
    tables = ["emails", "scope", "scored", "filtered", "top_threads", "final_five"]
    titles = ["Ingest, clean, deduplicate", "Time and participant scope", "Lexical, semantic, classifier features",
              "Look-alike flags; lexical adjustment", "Composite score; subject groups", "Merge checklist; select qualifying rows"]
    for filename, table in zip(filenames, tables):
        source = (ROOT / "src" / f"{filename}.py").read_text()
        assert re.search(r"CREATE OR REPLACE TABLE\s+" + table + r"\b", source)
    figure, axis = plt.subplots(figsize=(8.4, 7.5))
    axis.set(xlim=(0, 8.4), ylim=(0, 7.7))
    axis.axis("off")
    axis.text(2.65, 7.37, "Course JSON email corpus", ha="center", va="center", fontsize=12)
    positions = [6.35, 5.37, 4.39, 3.41, 2.43, 1.45]
    for index, (y, title, table) in enumerate(zip(positions, titles, tables), 1):
        suffix = "scope (+ seed and people tables)" if index == 2 else table
        box(axis, 0.25, y, 4.8, 0.70, f"{index}. {title}\nDuckDB: {suffix}", size=10.7)
        if index == 1:
            arrow(axis, (2.65, 7.16), (2.65, y + 0.74))
        else:
            arrow(axis, (2.65, positions[index - 2] - 0.04), (2.65, y + 0.74))
    box(axis, 5.65, 4.36, 2.35, 0.82, "Manual training labels\nlabels.csv", GREEN, 10)
    arrow(axis, (5.61, 4.62), (5.10, 4.62), color="#407d48")
    arrow(axis, (5.10, 4.96), (5.61, 4.96), dashed=True, color="#407d48")
    axis.text(6.8, 5.60, "to_label.csv\nuncertain.csv (optional loop)", ha="center", va="center", fontsize=9.5)
    arrow(axis, (6.8, 5.33), (6.8, 5.22), dashed=True, color="#407d48")
    box(axis, 5.65, 1.40, 2.35, 0.90, "Human checklist sheets\nreview_r1 / review_r2\noptional resolution", GREEN, 9.7)
    arrow(axis, (5.08, 2.76), (6.82, 2.34), color="#407d48")
    axis.text(6.8, 2.65, "Export top candidates", ha="center", fontsize=9)
    arrow(axis, (5.61, 1.80), (5.10, 1.80), color="#407d48")
    arrow(axis, (2.65, 1.40), (2.65, 0.93))
    axis.text(2.65, 0.70, "Selected evidence references\n(based on review CSV inputs)", ha="center", va="center", fontsize=10)
    axis.legend(handles=[Patch(facecolor=BLUE, edgecolor=EDGE, label="Automated processing"),
                         Patch(facecolor=GREEN, edgecolor=EDGE, label="Human input")],
                loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=2, frameon=False, fontsize=9.5)
    save_figure(figure, "figure01_pipeline_architecture", "Implemented six-stage workflow. Blue boxes show automated processing and green boxes show human inputs. The dashed labeling loop is optional; its presence does not establish completed additional labeling rounds.",
                [f"src/{name}.py" for name in filenames] + ["Makefile", "config/review.yaml"], "report_materials/scripts/static_figures.py")
    plt.close(figure)


def directory_lines(paths, directory):
    names = sorted(path.split("/", 1)[1] for path in paths if path.startswith(directory + "/"))
    return [directory + "/  [tracked]"] + ["  " + name for name in names]


def repository():
    paths = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    left = directory_lines(paths, "src") + [""] + directory_lines(paths, "tests")
    right = ["Repository root  [tracked]"] + ["  " + path for path in paths if "/" not in path]
    for directory in ("config", "labels"):
        right += [""] + directory_lines(paths, directory)
    ignored = []
    for name in ("data/", "reports/", ".venv-py311/"):
        if subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0:
            ignored.append("  " + name)
    right += ["", "Default output/cache paths [ignored]"] + ignored
    right += ["  reproduction/local/ (under materials)"]
    right += ["", "report_materials/  [new support]"]
    right += ["  " + path.name + "/" for path in sorted(MATERIALS.iterdir()) if path.is_dir()]
    line_count = max(len(left), len(right))
    figure, axes = plt.subplots(1, 2, figsize=(10, line_count * 0.19), gridspec_kw={"width_ratios": [1, 1.15]})
    for axis, lines in zip(axes, (left, right)):
        axis.axis("off")
        axis.set(xlim=(0, 1), ylim=(-0.5, line_count))
        for index, line in enumerate(lines):
            axis.text(0, line_count - index - 0.5, line, ha="left", va="top", fontfamily="DejaVu Sans Mono", fontsize=12)
    figure.tight_layout(w_pad=1.5)
    save_figure(figure, "figure05_repository_architecture", "Repository structure obtained from git ls-files, with ignored default output/cache paths identified through git check-ignore. This run's database and reports live in the ignored report_materials/reproduction/local copy. New report_materials files are supporting reproduction code, separate from the original pipeline.",
                ["git ls-files", "git check-ignore", ".gitignore"], "report_materials/scripts/static_figures.py")
    plt.close(figure)


if __name__ == "__main__":
    pipeline()
    repository()

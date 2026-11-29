import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MATERIALS = ROOT / "report_materials"


def write_table(name, rows, columns=None):
    if columns is None:
        columns = list(rows[0]) if rows else []
    directory = MATERIALS / "tables"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / f"{name}.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for row in rows:
        cells = []
        for column in columns:
            value = row.get(column)
            text = "unavailable" if value is None else str(value)
            cells.append(text.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    (directory / f"{name}.md").write_text("\n".join(lines) + "\n")


def save_figure(figure, name, caption, sources, script):
    directory = MATERIALS / "figures"
    directory.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf", "svg"):
        metadata = {}
        if extension == "pdf":
            metadata = {"CreationDate": None, "ModDate": None}
        elif extension == "svg":
            metadata = {"Date": None}
        figure.savefig(directory / f"{name}.{extension}", dpi=300, facecolor="white", bbox_inches="tight", metadata=metadata)
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text()) if path.exists() else {}
    manifest[name] = {"caption": caption, "sources": sources, "script": script,
                      "command": ".venv-py311/bin/python " + script,
                      "files": [f"report_materials/figures/{name}.{extension}" for extension in ("png", "pdf", "svg")]}
    path.write_text(json.dumps(manifest, indent=2) + "\n")


def query_rows(connection, query, parameters=None):
    result = connection.execute(query, parameters or [])
    columns = [item[0] for item in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]

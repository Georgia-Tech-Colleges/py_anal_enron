import hashlib
import io
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont
from pygments import highlight
from pygments.formatters import ImageFormatter
from pygments.lexers import get_lexer_for_filename

from material_utils import MATERIALS, ROOT


EXCERPTS = [
    ("01_normalization_md5", "src/textutil.py", 24, 33, "normalize_text / body_hash"),
    ("02_email_fields", "src/s1_prepare.py", 37, 58, "_row"),
    ("03_scope_sql", "src/s2_scope.py", 198, 219, "main (scope SQL)"),
    ("04_network_weights_neighbors", "src/s2_scope.py", 81, 105, "_neighbors"),
    ("05_semantic_similarity", "src/s3_score.py", 77, 92, "_fill_semantic"),
    ("06_tfidf_logistic_cv", "src/classify.py", 14, 32, "fit_classifier"),
    ("07_lookalike_rules", "src/lookalike.py", 20, 32, "lookalike_reason"),
    ("08_composite_score", "src/rank.py", 19, 36, "lexicon_unit / final_score"),
    ("09_final_selection", "src/review_util.py", 76, 107, "pick_final"),
    ("10_make_targets", "Makefile", 12, 38, "stage targets"),
    ("11_scope_parameters", "config/scope.yaml", 8, 24, "date and threshold settings"),
    ("12_ranking_weights", "config/weights.yaml", 4, 13, "ranking settings"),
    ("13_review_parameters", "config/review.yaml", 11, 24, "checklist and selection settings"),
]


def main():
    commit = json.loads((MATERIALS / "reproduction/run_manifest.json").read_text())["source_commit"]
    output = MATERIALS / "code_snippets"
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, source, first, last, function in EXCERPTS:
        original = (ROOT / source).read_bytes()
        committed = subprocess.check_output(["git", "show", f"{commit}:{source}"], cwd=ROOT)
        if original != committed:
            raise ValueError(f"Source differs from cited commit: {source}")
        code = "".join(original.decode().splitlines(keepends=True)[first - 1:last])
        suffix = ".yaml" if source.endswith(".yaml") else ".mk" if source == "Makefile" else ".py"
        text_path = output / (name + suffix)
        text_path.write_text(code)
        formatter = ImageFormatter(style="friendly", font_name="Menlo", font_size=34,
                                   line_numbers=True, line_number_start=first, image_pad=18,
                                   line_number_bg="#ffffff", background_color="#ffffff")
        formatter.background_color = "#ffffff"
        lexer = get_lexer_for_filename(source)
        rendered = Image.open(io.BytesIO(highlight(code, lexer, formatter))).convert("RGB")
        metadata = [f"{source}:{first}-{last}  |  {function}", f"Original commit {commit}"]
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 24)
        measure = ImageDraw.Draw(rendered)
        width = max(rendered.width, max(measure.textbbox((0, 0), line, font=font)[2] for line in metadata) + 40)
        image = Image.new("RGB", (width, rendered.height + 100), "white")
        draw = ImageDraw.Draw(image)
        for index, line in enumerate(metadata):
            draw.text((20, 12 + index * 34), line, fill="#3a4b59", font=font)
        image.paste(rendered, (0, 100))
        image_path = output / (name + ".png")
        image.save(image_path, dpi=(300, 300))
        manifest.append({"name": name, "source": source, "function": function, "first_line": first,
                         "last_line": last, "commit": commit, "source_sha256": hashlib.sha256(original).hexdigest(),
                         "excerpt_sha256": hashlib.sha256(code.encode()).hexdigest(), "omissions": "none within selected range",
                         "text": str(text_path.relative_to(ROOT)), "image": str(image_path.relative_to(ROOT)),
                         "command": ".venv-py311/bin/python report_materials/scripts/render_code.py"})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Rendered {len(manifest)} exact source excerpts.")


if __name__ == "__main__":
    main()

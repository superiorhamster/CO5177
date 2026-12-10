"""Prepare standalone LaTeX report inputs from the recorded Image/Text runs.

Does not train models, modify notebooks, or publish website resources.
Run from the repository root: python -B scripts/prepare_model_reports.py
"""

import argparse
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path

from validate_oxford_notebooks import check_image, check_text

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = ROOT / "pages/assets/intel-image/oxford/20261209T125454Z"
DEFAULT_TEXT = ROOT / "pages/assets/vlsp-sentiment/oxford/20261209T122001Z"
DEFAULT_EDA = ROOT / "pages/assets/vlsp-sentiment/eda-v2/20261209T122001Z"
NAMES = {"mobilenet_v3_small": "MobileNetV3-Small", "vit_b_16": "ViT-B/16"}


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def pct(value):
    return f"{100 * float(value):.2f}"


def table(dest, name, caption, columns, rows, widths=None):
    spec = widths or ("l" + "r" * (len(columns) - 1))
    body = "\n".join(" & ".join(map(str, row)) + r" \\" for row in rows)
    tex = (
        "\\begin{table}[H]\n\\centering\\small\n"
        f"\\caption{{{caption}}}\\label{{tab:{name}}}\n"
        f"\\begin{{tabular}}{{{spec}}}\\toprule\n"
        + " & ".join(columns) + r" \\\midrule" + "\n" + body
        + "\n\\bottomrule\\end{tabular}\n\\end{table}\n"
    )
    (dest / "tables" / f"{name}.tex").write_text(tex)


def prepare_fonts(dest):
    font_dir = Path('/usr/share/fonts/truetype/msttcorefonts')
    names = ('Times_New_Roman.ttf', 'Times_New_Roman_Bold.ttf',
             'Times_New_Roman_Italic.ttf', 'Times_New_Roman_Bold_Italic.ttf')
    for name in names:
        target = dest / 'fonts' / name
        if (font_dir / name).is_file():
            shutil.copy2(font_dir / name, target)
        elif not target.is_file():
            raise FileNotFoundError(f'Missing Times New Roman font: {target}')
    license_path = Path('/usr/share/doc/ttf-mscorefonts-installer/READ_ME!.gz')
    if license_path.is_file():
        with gzip.open(license_path, 'rt', encoding='cp1252') as stream:
            (dest / 'fonts/LICENSE.txt').write_text(stream.read(), encoding='utf-8')
    elif not (dest / 'fonts/LICENSE.txt').is_file():
        raise FileNotFoundError('Times New Roman EULA must accompany the bundled fonts')
    for old_font in (dest / 'fonts').glob('DejaVu*.ttf'):
        old_font.unlink()


def prepare(kind, source, figures, evidence, *, recorded_run=True):
    execution = None
    if recorded_run:
        filename = "sentimentanalysis.ipynb" if kind == "text" else "intel_image_classification_trained.ipynb"
        notebook = ROOT / "ipynb" / kind / filename
        execution = json.loads(notebook.read_text())["metadata"]["verified_execution"]
        assert execution["status"] == "passed" and execution["mode"] == "full"
        assert execution["fresh_kernel"] and not execution["smoke_test"]
        assert execution["run_id"] == source.name, "Report source differs from verified notebook run"
        source_metadata = json.loads((source / "source.json").read_text())
        assert source_metadata["notebook_sha256"] == hashlib.sha256(notebook.read_bytes()).hexdigest()
    dest = ROOT / "report" / kind
    for sub in ("figures", "tables", "evidence", "fonts"):
        (dest / sub).mkdir(parents=True, exist_ok=True)
    prepare_fonts(dest)
    shutil.copy2(ROOT / "HCMUT_RP_template/SoftEng_252/hcmut.png", dest / "hcmut.png")
    shutil.copy2(ROOT / "report/model-report-style.tex", dest / "report-style.tex")
    manifest = []
    for original, target in figures + evidence:
        shutil.copy2(original, dest / target)
        manifest.append({
            "source": str(original.relative_to(ROOT)), "copy": target,
            "sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
        })
    provenance = {"run_id": source.name if recorded_run else None, "kind": kind, "files": manifest,
                  "body_font": "Times New Roman",
                  "verification_scope": "Recorded outputs only; no new training or public Colab access test."}
    run_description = f"Evidence: saved outputs in {source.name}, seed 42; no run date asserted.\n"
    if execution is not None:
        eda_name = "sentimentanalysis_eda.ipynb" if kind == "text" else "intel_image_classification_eda.ipynb"
        eda_notebook = ROOT / "ipynb" / kind / eda_name
        eda_execution = json.loads(eda_notebook.read_text())["metadata"]["verified_execution"]
        assert eda_execution["status"] == "passed" and eda_execution["runtime"] == "CPU"
        assert eda_execution["batch_id"] == execution["batch_id"] and not eda_execution["smoke_test"]
        (dest / "evidence/execution.json").write_text(json.dumps({
            "training": execution, "eda": eda_execution,
        }, ensure_ascii=False, indent=2) + "\n")
        provenance.update({"batch_id": execution["batch_id"],
            "verification_scope": "Fresh-kernel full Colab execution; metrics independently recomputed from predictions. Public Colab link access is separate.",
            "notebooks": [{"source": str(path.relative_to(ROOT)),
                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                          for path in (notebook, eda_notebook)]})
        run_description = (f"Verified full experiment: {source.name}, seed 42, Colab T4 (09/12/2026).\n"
                           "EDA ran independently on CPU in the same batch; see evidence/execution.json.\n")
    (dest / "evidence/provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n")
    (dest / "README.md").write_text(
        f"# SlightSeek - {kind.title()} report\n\n"
        "Upload this folder as an Overleaf project. Select XeLaTeX and main.tex.\n"
        "Times New Roman (regular, bold, italic, bold italic), its EULA, figures and metric tables are included; no BibTeX step is needed.\n\n"
        "Local build: run `tectonic main.tex`, or `xelatex main.tex` twice.\n"
        "Edit prose in main.tex; layout is in report-style.tex.\n\n"
        + run_description
        + "See evidence/provenance.json for original paths and SHA-256 checksums.\n"
        "Report preparation does not retrain models or establish public Colab link access.\n"
    )
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--text-results', type=Path, default=DEFAULT_TEXT)
    parser.add_argument('--eda-results', type=Path, default=DEFAULT_EDA)
    parser.add_argument('--image-results', type=Path, default=DEFAULT_IMAGE)
    args = parser.parse_args()
    IMAGE, TEXT, EDA = (path.resolve() for path in (args.image_results, args.text_results, args.eda_results))
    check_image(IMAGE)
    check_text(TEXT)
    assert json.loads((EDA / 'source.json').read_text())['cpu_only']
    image_figs = [(IMAGE / "eda" / (f + ".png"), "figures/" + f + ".png") for f in (
        "eda-samples", "eda-geometry", "eda-quality", "eda-class-counts", "eda-transforms")]
    image_figs += [(IMAGE / "figures" / (f + ".png"), "figures/" + f + ".png") for f in (
        "mobilenet_v3_small_learning_curves", "vit_b_16_learning_curves", "model_comparison",
        "mobilenet_v3_small_confusion", "vit_b_16_confusion", "vit_b_16_errors",
        "mobilenet_v3_small_gradcam")]
    image_files = ["source.json", "config.json", "experiment.json", "model_comparison.csv",
                   "overall_metrics.csv", "per_class_metrics.csv", "verification.json"]
    image_evidence = [(IMAGE / f, "evidence/" + f) for f in image_files]
    image_evidence += [(IMAGE / "eda" / f, "evidence/" + f) for f in (
        "class_counts.csv", "short_edge_summary.csv", "duplicate_removal_counts.csv")]
    im = prepare("image", IMAGE, image_figs, image_evidence)
    table(im, "image-counts", "Số ảnh theo lớp trước và sau làm sạch; test giữ nguyên 3.000 ảnh.",
          ["Lớp", "Train gốc", "Train", "Validation", "Test"],
          [[r[k] for k in ("class_name", "Train gốc hợp lệ", "train", "val", "test")]
           for r in read(IMAGE / "eda/class_counts.csv")])
    summary = read(IMAGE / "model_comparison.csv")
    table(im, "image-test", "Kết quả trên cùng 3.000 ảnh test; các độ đo tính theo phần trăm.",
          ["Mô hình", "Accuracy", "P macro", "R macro", "F1 macro"],
          [[NAMES[r["model"]]] + [pct(r[k]) for k in ("accuracy", "macro_precision", "macro_recall", "macro_f1")]
           for r in summary])
    table(im, "image-cost", "Quy mô mô hình và thời gian huấn luyện ghi nhận trên T4.",
          ["Mô hình", "Tham số", "Train (s)"],
          [[NAMES[r["model"]], f'{int(r["parameters"]):,}', f'{float(r["training_seconds"]):.1f}'] for r in summary])
    table(im, "image-splits", "Checkpoint cuối trên ba tập với preprocessing xác định.",
          ["Mô hình", "Tập", "Loss", "Accuracy (\\%)", "F1 macro (\\%)"],
          [[NAMES[r["model"]], r["split"], f'{float(r["loss"]):.4f}', pct(r["accuracy"]), pct(r["macro_f1"])]
           for r in read(IMAGE / "overall_metrics.csv")], "llrrr")
    stages = []
    for model, name in NAMES.items():
        d = json.loads((IMAGE / model / "training_summary.json").read_text())
        for r in d["stage_rows"]:
            stages.append([name, r["stage"], r["best_epoch"], pct(r["val_macro_f1"]), "Có" if r["selected"] else "Không"])
    table(im, "image-stages", "Chọn checkpoint bằng validation macro-F1; epoch tính trong từng giai đoạn.",
          ["Mô hình", "Giai đoạn", "Epoch", "Val F1 (\\%)", "Chọn"], stages, "llrrl")
    table(im, "image-classes", "Độ đo từng lớp trên test (\\%); mỗi lớp có cùng support ở hai mô hình.",
          ["Mô hình", "Lớp", "P", "R", "F1", "Support"],
          [[NAMES[r["model"]], r["class_name"], pct(r["precision"]), pct(r["recall"]), pct(r["f1"]), r["support"]]
           for r in read(IMAGE / "per_class_metrics.csv") if r["split"] == "test"], "llrrrr")

    text_figs = [(EDA / (f + ".png"), "figures/" + f + ".png") for f in (
        "eda_balance_audit", "eda_lengths_limits", "eda_signals_ngrams", "eda_feature_representations")]
    text_figs += [(TEXT / (f + ".png"), "figures/" + f + ".png") for f in ("model-comparison", "confusion-matrices")]
    text_figs += [(TEXT / "models" / model / version / "learning_curves.png",
                   f"figures/{model}-{version}-learning.png")
                  for model in ("cbow-cnn-bilstm", "phobert-base-v2") for version in ("base", "augmented")]
    text_figs += [(TEXT / "explanations" / (f + ".png"), "figures/" + f + ".png")
                  for f in ("svc-weights", "phobert-test-10", "phobert-test-1002")]
    text_files = ["source.json", "run.json", "summary.csv", "per_class_metrics.csv", "data_audit.csv", "augmentation_delta.csv"]
    text_evidence = [(TEXT / f, "evidence/" + f) for f in text_files]
    text_evidence += [(EDA / f, "evidence/" + f) for f in (
        "raw_audit.csv", "sequence_limits.csv", "tfidf_diagnostics.csv", "cbow_vocab_comparison.csv", "preprocessing_policy.json")]
    tx = prepare("text", TEXT, text_figs, text_evidence)
    summary = read(TEXT / "summary.csv")
    short = {"TF-IDF + LinearSVC": "TF-IDF + SVC", "CBOW + CNN + BiLSTM": "CBOW + CNN + BiLSTM", "PhoBERT-base-v2": "PhoBERT-base-v2"}
    table(tx, "text-test", "Sáu cấu hình trên cùng 1.050 câu test; các độ đo tính theo phần trăm.",
          ["Mô hình", "Dữ liệu", "Acc.", "P macro", "R macro", "F1 macro"],
          [[short[r["architecture"]], r["dataset"]] + [pct(r[k]) for k in ("accuracy", "macro_precision", "macro_recall", "macro_f1")]
           for r in summary], "llrrrr")
    table(tx, "text-cost", "Thời gian ghi nhận (giây); suy luận trên toàn bộ 1.050 mẫu test.",
          ["Mô hình", "Dữ liệu", "Tham số", "Train", "Test"],
          [[short[r["architecture"]], r["dataset"], f'{int(r["parameters"]):,}', f'{float(r["train_seconds"]):.2f}', f'{float(r["inference_seconds"]):.2f}']
           for r in summary], "llrrr")
    deltas = []
    for model in short:
        base, aug = [next(r for r in summary if r["architecture"] == model and r["dataset"] == ds) for ds in ("Base", "Augmented")]
        delta = 100 * (float(aug["macro_f1"]) - float(base["macro_f1"]))
        deltas.append([short[model], pct(base["macro_f1"]), pct(aug["macro_f1"]), f"{delta:+.2f}"])
    table(tx, "text-delta", "Chênh lệch macro-F1 Augmented so với Base (điểm phần trăm).",
          ["Mô hình", "Base (\\%)", "Augmented (\\%)", "$\\Delta$"], deltas)
    selected = []
    for model in ("cbow-cnn-bilstm", "phobert-base-v2"):
        for ds in ("base", "augmented"):
            d = json.loads((TEXT / "models" / model / ds / "training_summary.json").read_text())
            h = next(r for r in d["history"] if r["epoch"] == d["selected_epoch"])
            selected.append([short[d["architecture"]], d["dataset"], len(d["history"]), d["selected_epoch"], pct(h["val_macro_f1"])])
    table(tx, "text-checkpoints", "Số epoch thực chạy và checkpoint tốt nhất theo validation.",
          ["Mô hình", "Dữ liệu", "Đã chạy", "Chọn epoch", "Val F1 (\\%)"], selected, "llrrr")
    table(tx, "text-classes", "Độ đo từng lớp của PhoBERT trên test (\\%); support 350 câu/lớp.",
          ["Dữ liệu", "Nhãn", "Precision", "Recall", "F1"],
          [[r["dataset"], r["label"], pct(r["precision"]), pct(r["recall"]), pct(r["f1-score"])]
           for r in read(TEXT / "per_class_metrics.csv") if r["architecture"] == "PhoBERT-base-v2"], "lrrrr")
    for kind in ("image", "text"):
        print(f"Prepared report/{kind}: figures, evidence, and metric tables.")


if __name__ == "__main__":
    main()

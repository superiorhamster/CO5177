"""Prepare Tabular report tables/assets from saved notebook outputs; no training.

Run from the repository root: python -B scripts/prepare_tabular_report.py
"""

import csv
import hashlib
import json
import math
import re
from html.parser import HTMLParser
from pathlib import Path

from prepare_model_reports import ROOT, prepare, read, table

SOURCE = ROOT / "pages/assets/Adult_Census_Income_Results"
NOTEBOOK = ROOT / "ipynb/tabular/Adult_Census_Income_Modeling_Updated.ipynb"


class SavedTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("th", "td"):
            self.cell = ""

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ("th", "td") and self.cell is not None:
            self.row.append(self.cell.strip())
            self.cell = None
        elif tag == "tr":
            self.rows.append(self.row)


def main():
    notebook = json.loads(NOTEBOOK.read_text())
    figures = [(p, "figures/" + p.name) for folder in ("EDA_result", "Model_result")
               for p in sorted((SOURCE / folder).glob("*.png"))]
    evidence = [(p, "evidence/" + p.name)
                for p in sorted((SOURCE / "Model_result").iterdir())
                if p.suffix in (".csv", ".txt")]
    dest = prepare("tabular", NOTEBOOK, figures, evidence, recorded_run=False)
    tables = {}
    text_outputs = []
    for index, cell in enumerate(notebook["cells"]):
        outputs = []
        for output_index, output in enumerate(cell.get("outputs", [])):
            data = output.get("data", {})
            html = "".join(data.get("text/html", []))
            if "<table" in html:
                parser = SavedTable()
                parser.feed(html)
                tables[f"cell_{index}_output_{output_index}"] = parser.rows
            text = "".join(output.get("text", []))
            text += "".join(data.get("text/plain", []))
            markdown = "".join(data.get("text/markdown", []))
            if text or markdown:
                outputs.append({"output_index": output_index, "text": text, "markdown": markdown})
        text_outputs.append({"cell_index": index, "cell_type": cell["cell_type"],
                             "source": "".join(cell["source"]), "outputs": outputs})
    (dest / "evidence/notebook_tables.json").write_text(json.dumps(tables, ensure_ascii=False, indent=2) + "\n")
    (dest / "evidence/notebook_text_outputs.json").write_text(json.dumps(text_outputs, ensure_ascii=False, indent=2) + "\n")

    def saved(cell, output):
        return tables[f"cell_{cell}_output_{output}"][1:]

    table(dest, "tabular-missing", "Số ô thiếu theo cột trên toàn bộ 48.842 hàng.",
          ["Đặc trưng", "Số ô thiếu", "Tỷ lệ (\\%)"], [r for r in saved(6, 0) if int(r[1]) > 0])
    table(dest, "tabular-imputation", "Số ô thiếu trước và sau điền bằng tham số học trên Train.",
          ["Tập", "Trước điền", "Sau điền"], [r[1:] for r in saved(14, 0)])
    table(dest, "tabular-numeric", "Thống kê trên Train sau điền khuyết, trước capping.",
          ["Đặc trưng", "Trung bình", "Trung vị", "Độ lệch"],
          [[r[0], r[2], r[6], r[9]] for r in saved(18, 0)])
    table(dest, "tabular-categorical", "Các mức phân loại sau điền khuyết trên Train.",
          ["Đặc trưng", "Số mức", "Mức phổ biến nhất", "Tỷ lệ (\\%)"],
          [r[1:] for r in saved(18, 2)], "lrlr")
    capping = saved(21, 1)
    table(dest, "tabular-capping", "Biên capping học trên Train và số giá trị thay đổi ở từng tập.",
          ["Đặc trưng", "Biên dưới", "Biên trên", "Train", "Val", "Test"],
          [[r[1], "--" if r[4] == "0.0" else r[5], "--" if r[4] == "0.0" else r[6]]
           + [next(x[3] for x in capping if x[1] == split and x[2] == r[1])
              for split in ("Train", "Validation", "Test")]
           for r in saved(21, 0)])
    table(dest, "tabular-relevance", "Liên hệ với nhãn và Mutual Information trên Train; MI có đơn vị nat.",
          ["Đặc trưng", "Hệ số", "Giá trị", "MI"],
          [[r[1], r[2], r[3], r[4]] for r in saved(25, 0) + saved(25, 1)], "llrr")
    metrics = read(SOURCE / "Model_result/test_metrics.csv")
    table(dest, "tabular-test", "Kết quả trên 7.327 mẫu Test. Precision, Recall và F1 dành cho lớp dương.",
          ["Mô hình", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
          [[r["Mô hình"]] + [f'{float(r[k]):.4f}' for k in ("Accuracy", "Precision", "Recall", "F1", "ROC-AUC")]
           for r in metrics])
    # Counts recovered from full-precision metrics and support, visually checked
    # against the saved test_confusion_matrices.png. Not a new evaluation run.
    counts = []
    for row in metrics:
        tp = round(float(row["Recall"]) * 1753)
        fp = round(tp / float(row["Precision"])) - tp if tp else 0
        tn, fn = 5574 - fp, 1753 - tp
        assert tn + fp == 5574 and fn + tp == 1753
        computed = {"Accuracy": (tp + tn) / 7327,
                    "Precision": tp / (tp + fp) if tp + fp else 0,
                    "Recall": tp / 1753, "F1": 2 * tp / (2 * tp + fp + fn)}
        for key, value in computed.items():
            assert math.isclose(value, float(row[key]), abs_tol=1e-12), (row["Mô hình"], key)
        counts.append([row["Mô hình"], tn, fp, fn, tp, fp + fn])
    with (dest / "evidence/confusion_counts_derived.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["model", "TN", "FP", "FN", "TP", "errors"])
        writer.writerows(counts)
    table(dest, "tabular-confusion", "Số đếm khớp ma trận nhầm lẫn đã lưu; lớp dương là thu nhập trên 50.000 USD.",
          ["Mô hình", "TN", "FP", "FN", "TP", "Tổng lỗi"], counts)
    log = "\n".join(o["text"] for c in text_outputs if c["cell_index"] == 42 for o in c["outputs"])
    history = re.findall(r"Epoch\s+(\d+) \| Loss Train: ([\d.]+) \| Loss Validation: ([\d.]+)", log)
    assert len(history) == 18
    assert min(history, key=lambda row: float(row[2]))[0] == "008"
    with (dest / "evidence/mlp_history_from_output.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["epoch", "train_weighted_loss", "validation_weighted_loss"])
        writer.writerows(history)
    provenance_path = dest / "evidence/provenance.json"
    provenance = json.loads(provenance_path.read_text())
    provenance.update({"notebook": str(NOTEBOOK.relative_to(ROOT)),
                       "notebook_sha256": hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
                       "seed": 42, "run_date": None,
                       "derived_counts": "Full-precision metrics plus class support; matched against exported matrix image.",
                       "notebook_table_precision": "As displayed in saved outputs; no extra precision invented."})
    provenance_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n")
    print("Prepared report/tabular; all five metric rows match recovered confusion counts.")


if __name__ == "__main__":
    main()

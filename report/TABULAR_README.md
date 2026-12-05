# Báo cáo riêng Tabular

Báo cáo tiếng Việt sử dụng cùng mẫu HCMUT, font và bố cục với hai báo cáo Image/Text.
Nội dung dựa trên notebook hiện tại: Dummy, XGBoost, MLP, KNN và SVM; 89 chiều đầu vào;
SMOTENC riêng cho KNN; F1 dành cho lớp dương `>50K`.

- Nguồn LaTeX: [tabular/main.tex](tabular/main.tex).
- PDF: [SlightSeek-Tabular-report.pdf](../output/pdf/SlightSeek-Tabular-report.pdf).
- Nguồn Overleaf: [SlightSeek-Tabular-overleaf.zip](../output/reports/SlightSeek-Tabular-overleaf.zip).

Tải ZIP lên Overleaf, chọn **XeLaTeX** và **main.tex**. Font tiếng Việt, logo gốc,
hình thực nghiệm, bảng và dữ liệu đối chiếu được đóng gói sẵn. Không cần BibTeX.
Biên dịch cục bộ trong `report/tabular/` bằng `tectonic main.tex` hoặc chạy `xelatex main.tex` hai lần.

Nội dung văn xuôi nằm trong `main.tex`. Bố cục chung lấy từ `report/model-report-style.tex`.
Chuẩn bị lại bản sao hình và bảng từ notebook/CSV bằng:

```sh
python -B scripts/prepare_tabular_report.py
```

Script không sửa văn xuôi, không chạy notebook, không huấn luyện model và không xuất PDF/ZIP.
Các bảng EDA được trích từ output HTML đã lưu, giữ độ chính xác hiển thị.
CSV Test có độ chính xác đầy đủ; các số đếm ma trận nhầm lẫn được tính lại từ metric và support,
đối chiếu với hình gốc. `evidence/provenance.json` ghi SHA-256 notebook và các tệp nguồn.
Không suy ra ROC-AUC chỉ từ ma trận nhầm lẫn.

Báo cáo dùng bằng chứng đã lưu, seed 42; không khẳng định ngày chạy hoặc loại GPU khi thiếu metadata.
Chưa xác minh mới quyền truy cập Colab công khai hay Run all.
Các tệp `Saved_models/` không nằm trong PDF hoặc gói nguồn.
Bản PDF dùng trên website nằm trong `pages/reports/`; YouTube vẫn chờ bổ sung.

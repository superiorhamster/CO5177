# Hai báo cáo riêng Image và Text

Hai báo cáo tiếng Việt sử dụng bố cục bìa, logo, header và footer của
`HCMUT_RP_template/SoftEng_252`, cập nhật thông tin môn CO5177, nhóm SlightSeek,
học kỳ 261 và năm học 2026–2027. Mẫu gốc và báo cáo tổng hợp cũ được giữ nguyên.

| Báo cáo | Nguồn LaTeX | PDF |
| --- | --- | --- |
| Image: MobileNetV3-Small và ViT-B/16 | [image/main.tex](image/main.tex) | [SlightSeek-Image-report.pdf](../output/pdf/SlightSeek-Image-report.pdf) |
| Text: ba pipeline, Base/Augmented | [text/main.tex](text/main.tex) | [SlightSeek-Text-report.pdf](../output/pdf/SlightSeek-Text-report.pdf) |

Mỗi thư mục `image/` và `text/` là một dự án LaTeX độc lập, chứa hình,
bảng sinh từ kết quả gốc, font tiếng Việt kèm giấy phép và thư mục `evidence/`.
`evidence/provenance.json` ghi đường dẫn nguồn và SHA-256 của các hình/số liệu đã sao chép.

## Biên dịch và chỉnh sửa

Hai gói `output/reports/SlightSeek-Image-overleaf.zip` và
`output/reports/SlightSeek-Text-overleaf.zip` có thể tải lên Overleaf bằng Upload Project.
Chọn **XeLaTeX**, main document **main.tex**. Không dùng pdfLaTeX cho hai báo cáo này.
Font được đóng gói sẵn; không cần cài font ngoài. Nội dung chính nằm trong `main.tex`;
bố cục nằm trong `report-style.tex`.

Biên dịch tại từng thư mục bằng một trong hai cách:

```sh
xelatex main.tex
xelatex main.tex
```

Hoặc chạy `tectonic main.tex`. Tectonic cần tải bộ gói TeX ở lần đầu.
Không cần BibTeX vì tài liệu tham khảo nằm trong `thebibliography`.

Trong kho gốc, có thể cập nhật lại các bảng, bản sao hình và metadata bằng:

```sh
python -B scripts/prepare_model_reports.py
```

Script không sửa phần văn xuôi trong `main.tex`, không chạy huấn luyện và không đóng gói ZIP/PDF.
Bố cục chung được lấy từ `report/model-report-style.tex`; chỉnh file này trước khi chạy lại script.

## Phạm vi bằng chứng

- Image: chỉ sử dụng run `20261120T092606Z`, Intel v2, seed 42, T4.
- Text: chỉ sử dụng run `20261123T082052Z` và EDA cùng mã, VLSP v5, seed 42.
- Text có 4.033/7.982 mẫu **train**, thêm 1.009/1.996 mẫu validation riêng.
  Tổng sau làm sạch là 5.042/9.978; test chung 1.050 mẫu.
- Các độ đo lấy từ CSV, đối chiếu accuracy/macro-F1 với confusion matrix lưu sẵn.
  Khác biệt nhỏ với thư mục thực nghiệm cũ không được trộn vào báo cáo mới.
- Chưa chạy lại huấn luyện hoặc kiểm tra mới quyền truy cập và Run all trên Colab công khai.
  Bản PDF dùng trên website nằm trong `pages/reports/`; YouTube vẫn chờ bổ sung.

Hai báo cáo này là báo cáo riêng cho Image và Text; chúng chưa thay thế PDF tổng hợp
gồm cả Tabular được yêu cầu khi nộp LMS.

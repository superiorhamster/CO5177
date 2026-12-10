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
Times New Roman đủ bốn kiểu thường/đậm/nghiêng/đậm nghiêng được đóng gói cùng EULA;
font áp dụng cho văn bản, tiêu đề, bảng, caption và đoạn mã/đường dẫn trong tài liệu.
Chữ nằm sẵn trong ảnh biểu đồ vẫn thuộc hình thực nghiệm gốc; công thức dùng font toán TeX.
Không cần cài font ngoài. Nội dung chính nằm trong `main.tex`;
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
python -B scripts/build_model_report_pdfs.py
```

Script chuẩn bị nhận `--text-results`, `--eda-results`, `--image-results`; mặc định
dùng đúng các thư mục đã xác minh của lượt full 09/12/2026. Script này không sửa
văn xuôi trong `main.tex` và không chạy huấn luyện. Script build dùng Tectonic,
tạo hai PDF trong `output/pdf/` và ghi checksum nguồn/PDF trong
`output/reports/model-report-build.json`; chưa thay PDF trên website.

Render tất cả trang bằng `pdftoppm`, kiểm tra dấu tiếng Việt, bảng/hình, caption,
mục lục, số trang và tràn nội dung. Chỉ sau khi kiểm tra đạt mới chạy:

```sh
python -B scripts/build_model_report_pdfs.py --publish-reviewed
```

Bước này không biên dịch lại: nó kiểm nguồn và PDF vẫn khớp bản đã review,
sao chép vào `pages/reports/`, ghi provenance và tạo lại hai gói Overleaf.
Nếu nguồn hoặc PDF đã đổi, phải build và review lại. Bộ đồng bộ web chỉ đánh dấu
PDF hiện hành khi run ID, checksum PDF và nguồn LaTeX đều khớp; trường hợp khác
vẫn ghi rõ PDF lịch sử. Có thể đặt `XDG_CACHE_HOME` tới cache tạm nếu thư mục cache mặc định chỉ đọc.
Bố cục chung được lấy từ `report/model-report-style.tex`; chỉnh file này trước khi chạy lại script.

## Phạm vi bằng chứng

- Image: sử dụng run `20261209T125454Z`, Intel v2, seed 42, T4; EDA CPU chạy riêng cùng batch.
- Text: sử dụng run `20261209T122001Z` và EDA đã đồng bộ cùng mã thư mục, VLSP v5, seed 42.
- Text có 4.033/7.982 mẫu **train**, thêm 1.009/1.996 mẫu validation riêng.
  Tổng sau làm sạch là 5.042/9.978; test chung 1.050 mẫu.
- Các độ đo lấy từ CSV, đối chiếu accuracy/macro-F1 với confusion matrix lưu sẵn.
  Khác biệt nhỏ với thư mục thực nghiệm cũ không được trộn vào báo cáo mới.
- Cả bốn notebook đã chạy full ngày 09/12/2026 trong kernel mới, số thực thi liên tục,
  hai EDA trên CPU và hai train + eval trên T4. Xem `evidence/execution.json` và
  `runs/full-text-image-20261209/acceptance.json` để đối chiếu bằng chứng.
- Việc biên soạn không huấn luyện thêm. Quyền truy cập liên kết Colab công khai
  là kiểm tra riêng; code mới trên GitHub chỉ có sau phát hành.
  PDF dùng trên website nằm trong `pages/reports/`; YouTube vẫn chờ bổ sung.

Hai báo cáo này là báo cáo riêng cho Image và Text; chúng chưa thay thế PDF tổng hợp
gồm cả Tabular được yêu cầu khi nộp LMS.

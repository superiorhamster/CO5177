# Cập nhật report Text và Image — 09/12/2026

Đã đồng bộ web, nguồn LaTeX và PDF theo lượt full mới, không chạy lại mô hình. Xem [acceptance.json](acceptance.json) cho kết quả kiểm tra.

Đây là bản nghiệm thu trước khi đổi font. PDF/ZIP tương ứng được lưu riêng trong bảng dưới; bản hiện hành dùng Times New Roman, xem [lượt đổi font](../report-font-times-20261209/README.md).

| Report | Run nguồn | PDF | Gói nguồn Overleaf |
| --- | --- | --- | --- |
| Text | `20261209T122001Z` | [15 trang](../report-font-times-20261209/before/SlightSeek-Text-report.pdf) | [ZIP](../report-font-times-20261209/before/SlightSeek-Text-overleaf.zip) |
| Image | `20261209T125454Z` | [13 trang](../report-font-times-20261209/before/SlightSeek-Image-report.pdf) | [ZIP](../report-font-times-20261209/before/SlightSeek-Image-overleaf.zip) |

Text đã sửa kết luận: PhoBERT Augmented dẫn đầu (accuracy 79,90%, macro-F1 79,80%), tăng 1,41 điểm phần trăm macro-F1 so với Base; SVC và CNN vẫn giảm. Đã cập nhật từng lớp, số lỗi 211/1.050, thời gian và ví dụ lỗi theo CSV. Image cập nhật ViT lên accuracy 94,53%, macro-F1 94,66%; 164 lỗi, cặp glacier → mountain 50/553 và các chênh lệch/chi phí liên quan. Hai report có giải thích cách tách EDA CPU khỏi train + eval T4, khả năng chạy độc lập và các ngoại lệ cell dài.

Nguồn trong `report/text/` và `report/image/` có bảng, hình, evidence, metadata thực thi và provenance/SHA-256 mới. PDF dưới `pages/reports/` khớp byte với bản bàn giao ở `output/pdf/`. Hai ZIP khớp từng tệp nguồn hiện hành và không chứa trọng số mô hình. Không thay URL tải/preview PDF, logo hoặc tài nguyên video.

Đã render và xem toàn bộ 28 trang; sau chỉnh khoảng cách chữ cuối cùng, render lại tất cả, xác nhận 26 trang không đổi và xem riêng hai trang thay đổi. Không có tràn trang, chữ bị cắt, thiếu glyph hoặc tham chiếu chưa giải quyết. Text còn ba cảnh báo underfull mức thấp ở các đoạn dài đã được xem trực tiếp. Đã kiểm số liệu/evidence, checksum nguồn/PDF, ZIP parity, nội dung trích xuất và tọa độ chữ trong trang; links/assets/anchors, build site, cú pháp JS, pyflakes và diff check đều đạt. Chưa xem lại layout web trong trình duyệt do hạn chế điều hướng tệp cục bộ trước đó; không dùng cách vòng qua hạn chế.

## Các thay đổi để tự phát hành

- `report/text/`, `report/image/`, `report/IMAGE_TEXT_README.md`: nguồn, bảng/hình, evidence và hướng dẫn.
- `scripts/prepare_model_reports.py`, `scripts/build_model_report_pdfs.py`, `scripts/sync_oxford_reports.py`: chọn artifacts mới, dựng/review/publish PDF cục bộ và kiểm trạng thái PDF.
- Hai trang `pages/projects/text.html`, `pages/projects/image.html`; hai PDF `pages/reports/SlightSeek-Text-report.pdf`, `pages/reports/SlightSeek-Image-report.pdf`.
- Hướng dẫn `docs/NOTEBOOK_DESIGN_DECISIONS.md`, `docs/NOTEBOOK_FULL_RUN_GUIDE.md`; bằng chứng trong thư mục này.
- Bản web phụ thuộc bộ notebook và các thư mục assets mới của lượt full đã hoàn tất trước đó; cần đưa cả các tệp đó vào revision phát hành. Xem [bàn giao full](../full-text-image-20261209/README.md).
- `output/pdf/` và hai ZIP dưới `output/reports/` là bản bàn giao cục bộ; website dùng PDF trong `pages/reports/`.

Không commit, push hoặc deploy. Không đưa các xóa/sửa ngoài tác vụ như scratch, DOCX, kịch bản thuyết trình hoặc thay đổi Tabular vào bản report này. Quy trình dựng lại: [hướng dẫn](../../report/IMAGE_TEXT_README.md).

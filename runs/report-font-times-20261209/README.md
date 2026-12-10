# Times New Roman cho ba report — 09/12/2026

Đã đổi font văn bản, tiêu đề, bảng, caption và đoạn mã/đường dẫn trong cả ba nguồn LaTeX sang Times New Roman. Font thường, đậm, nghiêng và đậm nghiêng được sao chép nguyên byte, giữ tên tệp và đóng gói cùng EULA. Công thức dùng font toán TeX; chữ nằm trong ảnh biểu đồ vẫn thuộc bằng chứng hình gốc.

| Report | PDF mới | Gói nguồn Overleaf |
| --- | --- | --- |
| Text | [14 trang](../../output/pdf/SlightSeek-Text-report.pdf) | [ZIP](../../output/reports/SlightSeek-Text-overleaf.zip) |
| Image | [13 trang](../../output/pdf/SlightSeek-Image-report.pdf) | [ZIP](../../output/reports/SlightSeek-Image-overleaf.zip) |
| Tabular | [18 trang](../../output/pdf/SlightSeek-Tabular-report.pdf) | [ZIP](../../output/reports/SlightSeek-Tabular-overleaf.zip) |

Đã render và xem đủ 45 trang, kiểm font nhúng bằng `pdffonts`, Unicode tiếng Việt, tọa độ chữ trong trang, checksum nguồn/PDF và tính khớp của từng tệp trong ZIP. PDF dưới `pages/reports/` khớp byte với bản bàn giao. Không có tràn lề, thiếu glyph hoặc tham chiếu chưa giải quyết; mỗi report còn một cảnh báo underfull ở đoạn đã xem trực tiếp. Quy tắc dàn trang chung được điều chỉnh để tránh dòng đầu/cuối đoạn đứng lẻ.

Đã đối chiếu 95 tệp nội dung trước/sau: số liệu, bảng, hình và văn xuôi giữ nguyên. Riêng đường dẫn dataset Text đổi wrapper LaTeX từ `texttt` sang `path` để ngắt dòng; xác minh sau khi chuẩn hóa đúng wrapper này cho thấy văn bản không đổi. Hash ban đầu trong [content-before.json](content-before.json). Các PDF và ZIP trước đổi font được giữ trong [before/](before/) kèm [checksum](before-pdfs.json).

Pipeline chuẩn bị font chung áp dụng cho cả Tabular lẫn Text/Image. Script dựng nhận `--reports text image tabular`; phải dùng cùng danh sách khi gọi `--publish-reviewed`. Đã sửa tương thích của helper chuẩn bị Tabular để không áp điều kiện bằng chứng full Text/Image lên notebook Tabular lưu sẵn. Không chạy lại notebook hoặc huấn luyện.

`build_site.py --check`, `node --check`, `git diff --check`, pyflakes, liên kết PDF và kiểm tra trạng thái PDF Text/Image đều đạt. Kết quả chi tiết trong [acceptance.json](acceptance.json).

Không đổi CSS giao diện web, không commit, push hoặc deploy. Các tệp font mới dưới ba thư mục `report/*/fonts/` cần được đưa vào revision khi tự phát hành; font DejaVu không dùng nữa đã được loại khỏi các gói nguồn hiện hành.

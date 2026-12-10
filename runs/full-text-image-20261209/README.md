# Full Text và Image — 09/12/2026

**Đã nghiệm thu cả bốn notebook full trên Colab.** Xem [batch.json](batch.json) và [acceptance.json](acceptance.json) để đối chiếu trạng thái và kết quả kiểm tra độc lập. Lượt chạy từ 19:03 đến 21:15 ngày 09/12/2026 (UTC+7), bao gồm cấp runtime, truyền pretrained, thực thi và thu bằng chứng.

Thứ tự: Text EDA CPU → Image EDA CPU → Text train + eval T4 → Image train + eval T4. Dùng một runtime mỗi lần, seed 42, full dữ liệu, giữ cấu hình epoch và early stopping hiện hành. Nguồn notebook và báo cáo trước lượt chạy được giữ trong `before/`.

| Notebook | Runtime | Cell code chạy liên tục | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| [Text EDA](../../ipynb/text/sentimentanalysis_eda.ipynb) | CPU | 1–48 | [text-eda/](text-eda/) | Đạt full |
| [Image EDA](../../ipynb/image/intel_image_classification_eda.ipynb) | CPU | 1–51 | [image-eda/](image-eda/) | Đạt full |
| [Text train + eval](../../ipynb/text/sentimentanalysis.ipynb) | Tesla T4 | 1–89 | [text-full/](text-full/) | Đạt full |
| [Image train + eval](../../ipynb/image/intel_image_classification_trained.ipynb) | Tesla T4 | 1–80 | [image-full/](image-full/) | Đạt full |

Mỗi notebook chạy trong child kernel mới; số thực thi lấy từ kernel, không tự gán. `NOTEBOOK_SMOKE=0`, không có cell lỗi, không resume checkpoint huấn luyện cũ. Cả bốn runtime riêng đã giải phóng; truy vấn Colab sau lượt chạy xác nhận không còn session hoạt động.

## Kết quả Text

Toàn bộ 1.050 mẫu test dùng chung cho sáu cấu hình. Fit Base 4.033 mẫu và Augmented 7.982 mẫu sau làm sạch và chia validation. [CSV tổng hợp](text-full/artifacts/full-20261209T122001Z/summary.csv) và [dự đoán](text-full/artifacts/full-20261209T122001Z/predictions.csv).

| Mô hình | Dữ liệu | Accuracy (%) | Macro-F1 (%) |
| --- | --- | ---: | ---: |
| TF-IDF + LinearSVC | Base | 69,33 | 69,38 |
| TF-IDF + LinearSVC | Augmented | 68,57 | 68,53 |
| CBOW + CNN + BiLSTM | Base | 67,24 | 67,29 |
| CBOW + CNN + BiLSTM | Augmented | 66,00 | 65,93 |
| PhoBERT-base-v2 | Base | 78,38 | 78,39 |
| PhoBERT-base-v2 | Augmented | 79,90 | 79,80 |

CNN Base dừng sớm sau 9/15 epoch, chọn epoch 5; CNN Augmented chạy 15/15, chọn epoch 13. Cả hai PhoBERT chạy 6/6 và chọn epoch 5. LinearSVC fit một lần mỗi tập. Mọi checkpoint được chọn bằng validation, không dùng test để chọn.

## Kết quả Image

Kiểm toán 17.034 ảnh gốc, giữ 17.006 ảnh: train 11.204, validation 2.802, test 3.000. Manifest chuẩn bị của EDA và train + eval khớp hoàn toàn, không lấy subset. EDA có đủ bảy biểu đồ; train + eval giữ đường học, phân tích lỗi và Grad-CAM riêng. [CSV so sánh](image-full/artifacts/full/model_comparison.csv) và [manifest](image-full/artifacts/full/split_manifest.csv).

| Mô hình | Accuracy test (%) | Macro-F1 test (%) | Số epoch thực chạy | Checkpoint được chọn |
| --- | ---: | ---: | --- | --- |
| MobileNetV3-Small | 92,37 | 92,53 | 3 head + 13 fine-tuning | Fine-tuning epoch 9 |
| ViT-B/16 | 94,53 | 94,66 | 3 head + 11 fine-tuning | Fine-tuning epoch 7 |

Cả hai giai đoạn fine-tuning dừng sớm theo patience 4. Giới hạn cấu hình vẫn là 3 epoch head + tối đa 15 epoch fine-tuning. Một seed và hash pixel chưa bao quát gần trùng vẫn là giới hạn của kết luận.

## Kiểm tra và bàn giao

- Tính lại metrics, từng lớp và confusion matrix từ CSV cho đủ 6 cấu hình Text và 2 mô hình Image trên cùng test IDs.
- Kiểm SHA-256 của 8 checkpoint/preprocessor Text và 2 checkpoint Image; kiểm transfer manifest của tệp và từng phần.
- Kiểm schema notebook, ID duy nhất, nguồn code so với raw output, số thực thi, cell hash và bản tải website khớp nguồn.
- Kiểm protocol Text, chức năng chuẩn bị dùng chung và manifest Image, EDA CPU đầy đủ, luồng Markdown → code và ngoại lệ cell dài.
- Đã cập nhật [báo cáo Text](../../pages/projects/text.html), [báo cáo Image](../../pages/projects/image.html) và bản tải cả bốn notebook. Assets mới ở `pages/assets/vlsp-sentiment/oxford/20261209T122001Z/` và `pages/assets/intel-image/oxford/20261209T125454Z/`.
- `python -B scripts/build_site.py --check`, `node --check pages/assets/navigation.js` và `git diff --check` đều đạt. Links/assets/fragments tồn tại, IDs không trùng; anchors cũ, URL và preview PDF/video được giữ nguyên.
- Đã xem biểu đồ so sánh Text/Image và hình geometry Image EDA. Chưa kiểm tra lại layout/print trong trình duyệt: điều hướng tới tệp cục bộ bị chính sách trình duyệt chặn; không dùng cách vòng qua hạn chế này.
- PDF giữ bản lịch sử và có ghi chú trên web. Không commit, push hay deploy; assets, notebook và bằng chứng mới cần được đưa vào commit khi có yêu cầu phát hành. Liên kết Colab dùng nhánh `main` chỉ nhận code mới sau phát hành.

Nguồn code, raw output, events, log, transfer manifest và artifacts nằm trong từng thư mục. Các archive checkpoint chỉ lưu cục bộ, không xuất lên website. Token chỉ dùng tải snapshot PhoBERT gốc từ Hugging Face; tệp credential tạm đã xóa. Snapshot gốc khớp tất cả SHA-256 với snapshot từng được dùng trong smoke.

Hướng dẫn runner và cài kết quả: [NOTEBOOK_FULL_RUN_GUIDE.md](../../docs/NOTEBOOK_FULL_RUN_GUIDE.md). Giải thích từng lựa chọn và đánh đổi: [NOTEBOOK_DESIGN_DECISIONS.md](../../docs/NOTEBOOK_DESIGN_DECISIONS.md).

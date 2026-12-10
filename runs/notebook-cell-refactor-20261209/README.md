# Chuẩn hóa cell notebook Text và Image — 09/12/2026

Phạm vi: Text EDA, Text huấn luyện và Intel Image. Chỉ smoke huấn luyện; EDA chạy đầy đủ trên CPU. Không chạy lại full training, không commit/push/deploy. Giải thích các lựa chọn nằm trong [quyết định thiết kế](../../docs/NOTEBOOK_DESIGN_DECISIONS.md).

| Notebook | Code cell trước → sau | Cell dài nhất trước → sau | Lượt nghiệm thu | Trạng thái |
| --- | --- | --- | --- | --- |
| Text EDA | 6 → 48 | 124 → 28 dòng | `eda-cpu-local/` | CPU đạt, số thực thi 1–48 |
| Text huấn luyện | 13 → 89 | 149 → 45 dòng | `text-t4-parallel/` | T4 đạt, số thực thi 1–89 |
| Intel Image | 34 → 103 | 74 → 40 dòng | `image-t4-smoke/` | T4 đạt, số thực thi 1–103 |

Các cell thao tác đều không vượt 30 dòng. Ngoại lệ dài nằm ở setup, cấu hình hoặc một định nghĩa hàm cần giữ cùng trạng thái; lý do nằm trong metadata `length_exception`. Giữ notebook độc lập theo lựa chọn của người dùng.

## Bằng chứng

- `before/`: ba notebook có output full trước chỉnh sửa, đã so byte với HEAD tại thời điểm bắt đầu. Không chuyển output cũ sang cell mới.
- Mỗi lượt đạt có bản nguồn đã gửi, notebook output nguyên bản, `events.jsonl`, `execution_verification.json`, `driver.json`, `execution-log.txt`, `artifacts.zip` và thư mục artifacts đã giải nén.
- Notebook nguồn Text/Image mới không mang metadata `verified_execution` của full cũ. `verified_smoke_execution` liên kết tới output thật bằng SHA-256; source của các cell phải khớp và số thực thi phải liên tục.
- EDA giữ output CPU mới cùng provenance CPU. Các bảng `raw_audit.csv`, `sequence_limits.csv`, `tfidf_diagnostics.csv`, `cbow_vocab_comparison.csv` khớp các bảng EDA đã công bố.
- Image: tính lại metrics của MobileNetV3 và ViT từ predictions trên cùng 12 ảnh test; kiểm tra train/validation/test, per-class metrics và confusion matrix đều đạt. Notebook đã kiểm tra freeze/unfreeze, reload và trọng số sau Grad-CAM.

## Truy cập pretrained và các lượt thử

[PhoBERT-base-v2 chính thức](https://huggingface.co/vinai/phobert-base-v2) yêu cầu tài khoản có quyền truy cập. Lượt `eda-cpu/` dừng ở tokenizer vì thiếu quyền; giữ output lỗi để truy vết. Lượt `text-t4-smoke/` bị từ chối cấp runtime, chưa thực thi notebook.

Thông tin xác thực do người dùng cung cấp chỉ được dùng tải snapshot gốc từ Hugging Face về thư mục tạm cục bộ. Ban đầu cơ chế tự duyệt từ chối chuyển token sang Colab khi chưa có quyền cụ thể. Người dùng đã cho phép sau đó; lượt nghiệm thu tiếp tục phương án chỉ chuyển tệp pretrained và checksum, không cần chuyển token. Tệp credential tạm đã xóa, không đưa token vào notebook, source, log hoặc artifacts.

Snapshot gốc: revision `86cd7fd4c148980922ac11a2cf5e257f2ba639e1`. EDA chỉ dùng tokenizer gốc; Text dùng cả trọng số pretrained gốc. Không dùng checkpoint đã fine-tune thay thế pretrained. Mỗi tệp được kiểm tra SHA-256 tại runtime.

Phiên EDA `co5177-cells-eda-local` đã thực thi xong trước khi tiến trình điều khiển cục bộ bị ngắt; thu lại output và artifacts từ đúng phiên, đối chiếu đủ 48 sự kiện/cell rồi giải phóng VM. `execute_remote.py` tại lượt đó là template được tái tạo khi phục hồi; bằng chứng thực thi là nguồn notebook, output, log và manifest, không phải bản template này.

## Kiểm tra và giới hạn

Đã kiểm tra cấu trúc cell, AST, định dạng notebook, protocol chống rò rỉ Text, artifacts EDA và tính lại metrics Image. Text đã đạt đủ sáu cấu hình trên cùng 6 mẫu test smoke; metrics được tính lại từ predictions. Đã xác minh reload checkpoint và trọng số không đổi sau giải thích.

Liên kết/anchor HTML của Text/Image hợp lệ. Đã xem hình EDA và Grad-CAM từ artifacts; chưa preview giao diện website trong browser vì chính sách URL chặn `file://`. Giữ số liệu báo cáo full cũ; các nhãn tải notebook được điều chỉnh để không gán output full lịch sử cho nguồn mới.

Colab mở từ GitHub main chưa nhận bản sửa vì không phát hành. Bằng chứng mới và các script mới còn là thay đổi trong workspace; cần được đưa vào revision khi chủ repo quyết định phát hành.

Lượt `text-t4-local/` mất runtime khi truyền phần 26/33, trước khi thực thi notebook. Cleanup trả Not Found; truy vấn server sau đó xác nhận không còn phiên hoạt động. Lượt thử lại giữ kết nối kernel trong lúc truyền và upload song song có timeout/retry.

## Nghiệm thu cuối

- Text: 89 code cell, kernel sạch, T4; cả 6 cấu hình được tính lại từ CSV và khớp bảng xuất.
- Image: 103 code cell, kernel sạch, T4; 2 mô hình dùng cùng 12 ảnh test và metrics khớp CSV.
- EDA: 48 code cell trên CPU; bốn bảng trọng tâm khớp dữ liệu EDA lịch sử đã công bố.
- Các lượt nghiệm thu đều có số thực thi liên tục, không có output lỗi và đã giải phóng VM.
- Bản tải website khớp byte với ba notebook nguồn. Nguồn Text/Image giữ output smoke riêng; EDA có output CPU mới.

```sh
python -B scripts/validate_notebook_learning_flow.py
python -B scripts/check_text_data_protocol.py
python -B scripts/validate_oxford_notebooks.py --require-smoke --text-results runs/notebook-cell-refactor-20261209/text-t4-parallel/artifacts/smoke-20261209T040749Z --image-results runs/notebook-cell-refactor-20261209/image-t4-smoke/artifacts/smoke --eda-results runs/notebook-cell-refactor-20261209/eda-cpu-local/artifacts/vlsp_eda_results
python -B scripts/build_site.py --check
node --check pages/assets/navigation.js
git diff --check
```

Kiểm tra protocol cần numpy, pandas và scikit-learn; trong lần nghiệm thu dùng thư viện cài riêng dưới `/tmp/co5177-check-deps`, không sửa môi trường dự án. Runner cần Colab CLI đã đăng nhập, Python 3.11+ và có thể truyền snapshot gốc qua `--pretrained-directory`; giữ kết nối kernel trong lúc upload, chia gói có timeout/retry và truyền song song bốn gói.

## Phiên bản Image sau khi tách

Bảng và bằng chứng 103 cell ở trên thuộc notebook Image kết hợp trước khi tách. Phiên bản hiện tại có EDA CPU (51 cell) và train + eval T4 (80 cell), với lượt nghiệm thu độc lập tại [image-notebook-split-20261209](../image-notebook-split-20261209/README.md). Các bằng chứng lịch sử ở đây được giữ nguyên.

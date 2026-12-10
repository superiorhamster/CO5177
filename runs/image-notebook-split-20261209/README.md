# Tách notebook Image: EDA và train + eval — 09/12/2026

Hai notebook chạy độc lập từ kernel sạch, cùng dataset Intel Image Classification version 2, seed 42 và validation stratified 20%. Không cần trao đổi artifacts hoặc chia sẻ trạng thái giữa hai notebook.

| Notebook | Runtime | Code cell thực thi | Bằng chứng |
| --- | --- | --- | --- |
| `intel_image_classification_eda.ipynb` | CPU | 1–51 liên tục, không lỗi | `eda-cpu/` |
| `intel_image_classification_trained.ipynb` | T4, smoke | 1–80 liên tục, không lỗi | `train-eval-t4-smoke/` |

EDA có 7 biểu đồ: mẫu ảnh, hình học, chất lượng, mẫu cực trị, số lượng lớp, trùng lặp và transform. EDA kiểm toán đủ 17.034 ảnh gốc; có 17.006 ảnh sau chuẩn bị. Không huấn luyện, không nạp mô hình và không tải pretrained weights; torch/torchvision dùng cho preview transform trên CPU.

Train + eval tự nạp và kiểm toán ảnh, tính hash để chống rò rỉ và chia tập; không tính các thống kê brightness/contrast/Laplacian hoặc vẽ EDA. Giữ MobileNetV3, ViT, hai giai đoạn head/fine-tuning, đường học, evaluation, phân tích lỗi và Grad-CAM. Smoke dùng 48 ảnh train, 12 validation và 12 test; không thay số liệu full lịch sử trên website.

## Kiểm chứng

- Các hàm decode, pixel hash, làm sạch/chia tập, kiểm tra split và transform của hai notebook khớp theo AST.
- Manifest đầy đủ của EDA khớp train + eval và khớp lượt Image trước khi tách tại `runs/notebook-cell-refactor-20261209/image-t4-smoke/artifacts/smoke/`.
- Metrics train/validation/test, per-class metrics và confusion matrix của hai mô hình được tính lại độc lập từ CSV và đều khớp.
- Notebook kiểm tra freeze/unfreeze, chọn checkpoint, reload và trọng số không đổi sau Grad-CAM.
- Source cell được đối chiếu với output thật; số thực thi do kernel ghi, không tự gán.
- Đã tải notebook output, events, log và artifacts trước khi dừng VM; cả hai `driver.json` xác nhận `vm_released=true`.

`before/` giữ nguyên notebook kết hợp có provenance smoke trước khi tách. Các bằng chứng full và smoke cũ tiếp tục nằm trong các thư mục lịch sử; không gán chúng cho nguồn mới.

## Các lệnh đã chạy

```sh
python -B scripts/validate_notebook_learning_flow.py
python -B scripts/validate_image_notebook_split.py --eda-results runs/image-notebook-split-20261209/eda-cpu/artifacts/intel_eda_results --training-results runs/image-notebook-split-20261209/train-eval-t4-smoke/artifacts/smoke --baseline-results runs/notebook-cell-refactor-20261209/image-t4-smoke/artifacts/smoke
python -B scripts/validate_oxford_notebooks.py --require-smoke --image-results runs/image-notebook-split-20261209/train-eval-t4-smoke/artifacts/smoke
python -B scripts/build_site.py --check
node --check pages/assets/navigation.js
git diff --check
```

Đã kiểm tra schema notebook, bản tải website khớp byte với nguồn, liên kết/anchor và marker header/footer. Bản EDA tải xuống có output CPU mới; output smoke train + eval lưu riêng. Các phần mới dưới `ipynb/image/`, `pages/notebooks/`, `scripts/` và thư mục bằng chứng cần được đưa vào revision khi phát hành; chưa stage/commit/push/deploy. Không thêm liên kết Colab cho file EDA chưa có trên nhánh public: trang hướng dẫn tải file và upload vào Colab CPU.

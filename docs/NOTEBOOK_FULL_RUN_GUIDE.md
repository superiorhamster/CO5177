# Chạy full Text và Image trên Colab

Bộ hiện hành có bốn notebook: Text EDA, Text train + eval, Image EDA và Image train + eval. Hai EDA chạy đủ dữ liệu trên CPU; hai notebook huấn luyện chạy T4, seed 42, giữ early stopping và chọn checkpoint bằng validation. Full không ép chạy hết epoch nếu điều kiện dừng sớm đã đạt.

## Runner và cấu hình

`scripts/run_colab_smoke.py` giữ tên cũ để tương thích với lệnh smoke; thêm `--mode full` để dùng engine full trong `scripts/run_colab_full.py`. Mặc định vẫn là smoke. Runner full đặt `NOTEBOOK_SMOKE=0`, dùng child kernel mới và lưu số thực thi do kernel cấp.

```sh
python -B scripts/run_colab_smoke.py ipynb/text/sentimentanalysis_eda.ipynb --kind eda --mode full --session text-eda-full --directory runs/my-full/text-eda --config /tmp/my-colab-sessions.json --pretrained-directory /path/to/original-tokenizer
python -B scripts/run_colab_smoke.py ipynb/image/intel_image_classification_eda.ipynb --kind image-eda --mode full --session image-eda-full --directory runs/my-full/image-eda --config /tmp/my-colab-sessions.json
python -B scripts/run_colab_smoke.py ipynb/text/sentimentanalysis.ipynb --kind text --mode full --session text-full --directory runs/my-full/text-full --config /tmp/my-colab-sessions.json --pretrained-directory /path/to/original-phobert
python -B scripts/run_colab_smoke.py ipynb/image/intel_image_classification_trained.ipynb --kind image --mode full --session image-full --directory runs/my-full/image-full --config /tmp/my-colab-sessions.json
```

Chạy lần lượt, chờ thu đủ bằng chứng và giải phóng VM trước khi mở bước tiếp theo. Các session phải thuộc chính lượt chạy này. Thư mục pretrained cần `pretrained_source.json` ghi repository, revision, tên tệp, kích thước và SHA-256. Dùng bản pretrained gốc được cấp quyền; không lấy trọng số đã fine-tune thay thế. Token không đặt trong notebook hoặc log. Nếu không dùng snapshot cục bộ, cần cấu hình quyền Hugging Face hợp lệ trong môi trường Colab trước khi tải PhoBERT.

## Bằng chứng và thu tệp lớn

- Output được lưu sau từng cell và khi có lỗi; `events.jsonl` ghi sự kiện bắt đầu cell theo thứ tự.
- `execution_verification.json` ghi mode full, kernel sạch, GPU thực tế và chuỗi số thực thi.
- Runtime xuất `transfer_manifest.json` với SHA-256 cho từng tệp và từng phần. Host tải bốn phần song song, kiểm tra và ghép đúng thứ tự.
- Giữ kết nối kernel trong lúc truyền pretrained và thu kết quả. Runtime chỉ được dừng sau khi host xác nhận đã thu xong; lỗi được ghi riêng, không đánh dấu đạt.
- `selected-checkpoints.zip` chỉ lưu cục bộ dưới `runs/`, được Git ignore; báo cáo web chỉ nhận CSV, JSON và PNG.
- `--collect-existing` chỉ phục hồi thu bằng chứng từ đúng runtime còn tồn tại của lượt chạy có sẵn bản nguồn đã gửi. Không dùng cờ này để gọi lại notebook bằng kernel cũ hay tiếp tục huấn luyện từ checkpoint.

## Cài output và cập nhật báo cáo

`scripts/record_notebook_full.py` kiểm tra nguồn đã gửi so với output, số thực thi liên tục, mode và artifacts, rồi cài output full vào notebook nguồn và bản tải website. Chỉ lược bỏ log tiến trình; raw output được giữ riêng. Các thay đổi Markdown sau xác minh chỉ cập nhật thông báo trạng thái và được ghi trong metadata; code không thay đổi.

Bộ tạo báo cáo nhận `--eda-results` cho Text và `--image-eda-results` cho Image đã tách notebook. Kiểm tra manifest Image giữa EDA và train + eval trước khi ghép bằng chứng. PDF chỉ được ghi là hiện hành sau lượt dựng và review riêng, khi run ID, checksum PDF và các nguồn báo cáo khớp. Quy trình nằm trong [hướng dẫn báo cáo Text/Image](../report/IMAGE_TEXT_README.md); giữ nguyên URL và preview PDF.

Bước nghiệm thu gồm kiểm tra schema, protocol dữ liệu, metrics tính lại từ CSV, checksum/checkpoint, bản tải website, links/anchors và các lệnh build/JS/diff. Chỉ xác nhận cả bộ đạt khi đủ bốn lượt full và mọi kiểm tra cần thiết đã hoàn tất. Không tự commit, push hoặc deploy.

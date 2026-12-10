# Quyết định thiết kế notebook Text và Image

Áp dụng cho bốn notebook: Text EDA, Text train + eval, Image EDA và Image train + eval. Mục tiêu là giúp người mới đọc và chạy từ trên xuống, đồng thời giữ các protocol thí nghiệm hiện hành. Bằng chứng smoke nằm trong [lượt chỉnh cell](../runs/notebook-cell-refactor-20261209/README.md) và [lượt tách Image](../runs/image-notebook-split-20261209/README.md); trạng thái lượt full mới được ghi riêng trong [full Text và Image](../runs/full-text-image-20261209/README.md).

Lượt full ngày 09/12/2026 đã nghiệm thu cả bốn notebook trong kernel mới: hai EDA CPU, hai train + eval T4. Metrics được tính lại từ dự đoán, checkpoint được đối chiếu SHA-256 và manifest Image khớp giữa hai notebook; số liệu chi tiết nằm trong README của lượt full.

| Lựa chọn | Lý do | Áp dụng cụ thể | Đánh đổi / giới hạn |
| --- | --- | --- | --- |
| Một notebook là một bài học tuyến tính | Người đọc biết đầu vào, bước tiếp theo và sản phẩm cuối | Một tiêu đề `#`, overview, setup, chương `##`, tiểu mục và tổng kết | Cả Text và Image đều tách EDA CPU khỏi train + eval T4; mỗi file vẫn chạy độc lập |
| Một cell thực hiện một nhiệm vụ | Có thể xác định bước lỗi và kiểm tra dữ liệu trung gian | Tải dữ liệu, kiểm toán, làm sạch, chia tập, fit, đánh giá và giải thích có cell riêng | Các cell sử dụng kết quả của cell trước; không hứa chạy độc lập theo thứ tự bất kỳ |
| Import tập trung trong cell đầu | Tránh phụ thuộc vào import rải rác và giảm bất ngờ khi Restart & Run all | Thư viện chuẩn → cài dependency → import thư viện bên ngoài | Cell setup dài hơn 30 dòng trong hai notebook huấn luyện; đây là ngoại lệ có ghi metadata, tránh nén import thành các dòng khó đọc |
| Cấu hình tập trung ở cell thứ hai | Người mới có một chỗ để chỉnh đường dẫn, seed và chế độ chạy | Text dùng constants IN HOA; Image dùng `CONFIG` chứa dataclass có tên trường mô tả rõ | Dataclass giữ các tham số nhóm theo chức năng; hằng số suy ra lúc chạy được tính sau setup |
| Giữ một file notebook độc lập | Phù hợp lựa chọn của người dùng và cách upload notebook vào Colab | Hàm hỗ trợ ở các cell định nghĩa ngay trong notebook | Không cần tải `utils.py`; đổi lại có nhiều cell định nghĩa và một số cell dài hơn 30 dòng |
| Chia hàm theo ranh giới trạng thái | Dễ đọc và sửa mà không làm sai gradient hoặc chọn checkpoint | Tách optimizer, một epoch, lưu trạng thái, chọn checkpoint, kiểm tra reload và đánh giá một split | Một số hàm điều phối vẫn dài khoảng 30–45 dòng; không cắt một thân hàm qua nhiều cell hay thay bằng chuỗi mã `exec` |
| Markdown giải thích trước khi chạy | Người mới hiểu mục tiêu trước khi thấy cú pháp | Mỗi cell code có Markdown đứng trước; bước mạng/GPU và điều kiện truy cập có callout | Mô tả ngắn, không lặp lại từng dòng code |
| Output ngắn và có thể đối chiếu | Cho biết bước đã hoàn thành mà không làm trôi màn hình | Giữ bảng kiểm toán, bảng metrics, biểu đồ và thông báo hoàn tất; hàm định nghĩa được phép im lặng | Thông báo hoàn tất chỉ chứng minh cell đã chạy; xác minh kỹ thuật dựa trên assertion và artifacts |
| Tạo và hiển thị một figure trong cùng cell | Backend inline của Jupyter có thể đóng figure khi cell kết thúc | EDA tách hàm vẽ từng panel; cell thực thi tạo figure, gọi panel, lưu và hiển thị | Cell định nghĩa panel nằm trước cell hiển thị; không chia tùy ý theo số dòng |
| Tên biến thể hiện giai đoạn | Tránh biến `df` hoặc `data` bị dùng lại cho nhiều trạng thái ở notebook | Text có `raw_frames`, `cleaned_frames`, `training_frames`, `test_frame`; Image có `raw_datasets` | Biến cục bộ trong vòng lặp/hàm vẫn có thể dùng tên ngắn vì phạm vi đã rõ |
| Giữ protocol học máy hiện có | Đây là chỉnh cách trình bày và vận hành, không phải thay thiết kế thí nghiệm | Giữ version dữ liệu, seed, kiến trúc, cách fit vocabulary, kiểm tra giao test, validation và chọn checkpoint | Các giới hạn có sẵn, như thiếu lineage của augmentation, vẫn phải được nêu rõ |
| Smoke đi hết pipeline trên subset có đủ lớp | Lỗi thường nằm ở giao diện giữa tiền xử lý, mô hình và artifacts | Text: 3 pipeline × Base/Augmented; Image: MobileNetV3/ViT và cả head/fine-tuning, reload, đánh giá, Grad-CAM | Metrics subset không dùng để đánh giá mô hình hoặc thay kết quả full trên báo cáo |
| Full giữ dữ liệu và điều kiện dừng gốc | Kết quả chất lượng cần toàn bộ dữ liệu sau kiểm toán và thời gian huấn luyện đúng protocol | Tắt `NOTEBOOK_SMOKE`; giữ seed 42, tối đa 15 epoch CNN, 6 epoch PhoBERT; Image tối đa 3 epoch head và 15 epoch fine-tuning | Full có thể dừng sớm theo validation; không ép đủ epoch hoặc dùng test để chọn checkpoint |
| EDA chạy đầy đủ trên CPU | Các phép đo độ phủ và phân vị cần toàn bộ dữ liệu; EDA không có bước huấn luyện | Text EDA giữ bốn biểu đồ; Image EDA giữ bảy biểu đồ cùng các CSV chẩn đoán | EDA mất thời gian tải, tách từ hoặc giải mã ảnh; đổi lại số liệu mô tả không bị ảnh hưởng bởi subset smoke |
| Dùng pretrained gốc được cấp quyền | Mô hình cần tải được hợp lệ và có thể truy vết | Hỗ trợ `PHOBERT_MODEL_PATH`; runner chuyển snapshot gốc kèm revision và SHA-256 sang runtime, không chuyển token | File đã fine-tune không được dùng thay pretrained gốc khi chạy smoke hoặc full; notebook mặc định vẫn dùng model ID chính thức |
| Kernel mới và số thực thi thật | Phát hiện phụ thuộc vào trạng thái ngầm và đáp ứng yêu cầu số thứ tự liên tục | Runner tạo child kernel bằng `nbclient`, chạy tuần tự và lấy `execution_count` từ kernel | Không tự gán số thực thi. Chỉ nói đã đạt khi có output và manifest tương ứng |
| Cell ID duy nhất, định dạng notebook 4.5 | Tránh ID trùng khi chia cell và lỗi schema khi mở bằng công cụ Jupyter | Tạo ID ổn định cho từng cell, nâng minor version từ 4 lên 5 khi cần | Chỉ thay metadata định dạng; nguồn code và output thực thi được đối chiếu riêng |
| Bằng chứng từng lượt tách khỏi lịch sử | Không biến kết quả lưu cũ thành bằng chứng cho code mới | Bản gốc có output được lưu trong `before/`; output smoke/full, log, nguồn đã gửi và artifacts lưu theo từng lượt | Sau chạy chỉ cập nhật Markdown trạng thái có ghi nhận; sửa code cần chạy lại chế độ tương ứng trước khi xác nhận |
| Đồng bộ notebook và báo cáo từ full đã xác minh | Người đọc cần đối chiếu được bảng, biểu đồ và dự đoán của cùng một lượt | Các bản dưới `pages/notebooks/` khớp nguồn; web lấy CSV/PNG từ full mới sau nghiệm thu; PDF chỉ được ghi hiện hành sau khi dựng, review và kiểm checksum cùng lượt | Colab từ nhánh GitHub chỉ có bản mới sau khi phát hành; công việc này không commit, push hay deploy |
| Giải phóng runtime sau khi thu bằng chứng | Tránh mất artifacts và tránh giữ VM nhàn rỗi | Runner tải notebook, log thực thi, manifest và ZIP bằng chứng trước khi dừng phiên riêng | Lỗi tải bằng chứng phải được báo riêng; cell chạy thành công chưa đủ để kết luận bàn giao đạt |

## Cách đọc bằng chứng

- `before/`: snapshot notebook và báo cáo trước lượt chỉnh sửa hoặc thực thi được ghi trong README tương ứng.
- Các thư mục lần chạy: bản nguồn đã gửi, output nguyên bản, `execution_verification.json`, `driver.json`, log và artifacts.
- `execution_verification.json`: chứng minh kernel sạch, chế độ smoke/full và chuỗi số thực thi; `verification.json` trong artifacts kiểm tra pipeline và kết quả xuất. Các validator tính lại metrics từ CSV, kiểm tra checkpoint và đối chiếu manifest độc lập.
- Trạng thái `failed` ở một lượt thử được giữ lại để giải thích nguyên nhân; chỉ lượt được chỉ định thành công trong README là bằng chứng nghiệm thu.

## Tách Image thành EDA và train + eval

Image hiện gồm `intel_image_classification_eda.ipynb` (CPU) và `intel_image_classification_trained.ipynb` (T4). EDA sở hữu các thống kê, biểu đồ chất lượng, so sánh transform và khuyến nghị; train + eval giữ đường học, metrics, phân tích lỗi và Grad-CAM.

Hai file chạy độc lập, cùng tự nạp dataset v2 và áp dụng seed 42, kiểm toán ảnh, loại train trùng test, loại train mâu thuẫn/trùng và chia validation stratified 20%. Việc lặp lại phần chuẩn bị tối thiểu giúp tránh phụ thuộc vào file EDA đã chạy hoặc trạng thái kernel; các hàm dùng chung và manifest được đối chiếu khi nghiệm thu. Train chỉ giải mã/hash để kiểm tra chất lượng hợp lệ và chống rò rỉ, không tính lại các thống kê brightness/contrast/Laplacian hay vẽ EDA.

EDA dùng torch/torchvision cho phép biến đổi ảnh trên CPU và xem trước đầu vào; không khởi tạo mô hình, không tải pretrained weights và không dùng Grad-CAM. Chữ ký checkpoint vẫn được tạo trong train + eval từ cấu hình và manifest thực tế, vì đó là điều kiện để nạp checkpoint đúng thí nghiệm.

## Vận hành lượt full

Chạy lần lượt bốn notebook, giải phóng runtime sau khi tải đủ bằng chứng rồi mới mở runtime tiếp theo. Điều này tránh cạnh tranh tài nguyên và giúp phân biệt lỗi thực thi với lỗi tải tệp. Checkpoint lớn được chia phần, kiểm SHA-256 từng phần và toàn tệp; raw output được giữ riêng với bản notebook đã lược log tiến trình. Xem [hướng dẫn full](NOTEBOOK_FULL_RUN_GUIDE.md) để chạy lại và kiểm chứng.

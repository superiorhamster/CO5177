# Kịch bản thuyết trình Image và Text theo sườn notebook

Hai kịch bản dùng để trình bày trực tiếp trên notebook, mỗi bài khoảng 8–9 phút. Các mốc thời gian là gợi ý để tập nói, đã tính khoảng dừng ngắn khi chuyển mục và chỉ vào output.

Mở sẵn notebook có output. Dòng *Màn hình* là chỉ dẫn thao tác, không đọc thành lời. Phần văn xuôi bên dưới là lời nói. Số liệu dẫn từ output đã lưu trong chính notebook; không cần chạy lại huấn luyện trong lúc trình bày.

- [Image: 11 bước của notebook](#image)
- [Text: 4 mục chính của notebook](#text)

## Image

Nguồn duy nhất: [intel_image_classification_trained.ipynb](../ipynb/image/intel_image_classification_trained.ipynb). Trình bày lần lượt từ mục `(1)` đến `(11)` trong notebook.

### (1) Giới thiệu · 0:00–0:35

*Màn hình: Đặt ở đầu notebook, mục `(1) Giới thiệu`; chỉ tên hai mô hình và hai câu hỏi thực nghiệm.*

Em chào thầy cô và các bạn. Em đại diện nhóm SlightSeek trình bày notebook phân loại ảnh cảnh Intel. Bài toán có sáu lớp, gồm công trình, rừng, sông băng, núi, biển và đường phố.

Nhóm so sánh MobileNetV3-Small với ViT-B/16. Notebook tập trung vào hai câu hỏi: fine-tuning cải thiện bao nhiêu so với chỉ học phần phân loại, và checkpoint cuối dự đoán tốt đến đâu trên tập test. Em sẽ đi lần lượt theo 11 bước đang có trong notebook.

### (2) Tải và nạp dữ liệu · 0:35–1:05

*Màn hình: Chuyển đến `(2) Tải và nạp dữ liệu`, dừng ở bảng số ảnh train/test.*

Dữ liệu sử dụng là Intel Image Classification phiên bản 2. Tập gốc có 14.034 ảnh train và 3.000 ảnh test đã gán nhãn. Cả hai mô hình cùng sử dụng nguồn dữ liệu này.

Dataset còn có thư mục ảnh dự đoán chưa gán nhãn. Phần đó được giữ ngoài thực nghiệm có giám sát. Sau khi nạp dữ liệu, notebook chuyển sang kiểm tra từng ảnh trước khi chia tập phát triển.

### (3) Tiền xử lý và chia tập · 1:05–2:05

*Màn hình: Đi qua `3.1. Kiểm toán ảnh`, bảng lý do loại ảnh ở `3.2. Làm sạch và chia validation`, rồi đến `3.3. Transform và Dataset`.*

Notebook kiểm tra ảnh có đọc được hay không, nhãn có hợp lệ hay không và tính hash trên nội dung pixel RGB để tìm ảnh trùng chính xác.

Từ train gốc, nhóm loại 28 ảnh: 20 ảnh thuộc nhóm mâu thuẫn nhãn, 3 ảnh trùng với test và 5 bản sao cùng nhãn. Sau làm sạch, dữ liệu phát triển được chia phân tầng thành 11.204 ảnh train và 2.802 ảnh validation, với seed 42. Test giữ 3.000 ảnh.

Train dùng crop ngẫu nhiên, lật ngang và thay đổi màu nhẹ. Validation và test dùng preprocessing xác định theo pretrained weights. Các đầu vào đều được đưa về crop 224 nhân 224 và chuẩn hóa phù hợp. Notebook cũng kiểm tra hash giữa các tập để hạn chế rò rỉ do ảnh trùng chính xác.

### (4) EDA — dữ liệu gốc và đầu vào mô hình · 2:05–3:05

*Màn hình: Lần lượt chỉ ảnh mẫu, bảng kích thước, biểu đồ chất lượng, số ảnh theo lớp và hình `4.2. Xem ảnh sau transform`.*

Ở bước EDA, nhóm quan sát ảnh gốc và cả đầu vào sau biến đổi. Bảng kích thước cho thấy cạnh ngắn trung vị là 150 pixel. Có một số ảnh nhỏ hơn, nên việc đưa ảnh về 224 nhân 224 phục vụ đầu vào của mô hình; resize không tạo thêm chi tiết từ ảnh gốc.

Các biểu đồ tiếp theo mô tả độ sáng, độ tương phản và mức biến thiên tại các cạnh. Những chỉ số này giúp chọn ảnh cần xem lại bằng mắt. Một ảnh ít cạnh vẫn có thể là cảnh hợp lệ, nên nhóm đọc các chỉ số cùng ảnh mẫu.

Ở hình sau transform, em chỉ phần nội dung còn lại sau crop. Đây là phần cảnh mô hình thực sự nhìn thấy. Nhờ đó, khi phân tích một dự đoán sai, ta có thể kiểm tra cả ảnh đầu vào thay vì chỉ nhìn ảnh gốc.

### (5) Xây dựng mô hình · 3:05–3:35

*Màn hình: Đến `(5) Xây dựng mô hình`, chỉ hàm `build_model` và hai chỗ thay classifier/head.*

Hai mô hình đều bắt đầu từ pretrained weights ImageNet. Nhóm thay đầu phân loại cuối bằng sáu đầu ra, tương ứng với sáu lớp cảnh.

Notebook khởi tạo và xử lý từng mô hình lần lượt để quản lý bộ nhớ GPU. Phần khác nhau nằm ở backbone MobileNetV3-Small và ViT-B/16; dữ liệu, cách chia tập và tiêu chí lựa chọn checkpoint được dùng thống nhất.

### (6) Huấn luyện mô hình · 3:35–4:30

*Màn hình: Đến `(6) Huấn luyện mô hình`; chỉ phần cấu hình hai giai đoạn và đoạn chọn checkpoint.*

Quá trình huấn luyện gồm hai giai đoạn. Trong ba epoch đầu, nhóm đóng băng backbone và chỉ học phần classifier. Backbone được giữ ở chế độ eval trong giai đoạn này.

Sau đó, notebook bắt đầu từ checkpoint head tốt nhất, mở toàn bộ backbone để fine-tune với learning rate nhỏ. Số epoch fine-tuning tối đa là 15; nếu validation macro-F1 không cải thiện trong bốn epoch liên tiếp thì dừng sớm.

Checkpoint cuối được chọn bằng validation macro-F1 giữa hai giai đoạn. Nếu bằng điểm thì ưu tiên checkpoint chỉ học head. Như vậy, tập test được giữ cho bước đánh giá sau khi lựa chọn checkpoint đã hoàn tất.

### (7) Vẽ đường học · 4:30–5:15

*Màn hình: Đến `(7) Vẽ đường học`; chỉ vạch chuyển sang fine-tuning và hai bảng stage.*

Các đường học thể hiện loss, accuracy và macro-F1 trên train và validation. Vạch đứt đánh dấu thời điểm bắt đầu mở backbone.

Trong output này, fine-tuning giúp validation macro-F1 của MobileNet tăng từ 92,80% lên 93,46%, tức tăng 0,66 điểm phần trăm. Với ViT, chỉ số tăng từ 93,39% lên 95,00%, tương đương 1,61 điểm phần trăm.

Cả hai mô hình đều chọn checkpoint từ giai đoạn fine-tuning. Đây là bằng chứng trong notebook để trả lời câu hỏi đầu tiên: ở lần chạy này, fine-tuning có cải thiện kết quả validation.

### (8) Đánh giá mô hình · 5:15–6:00

*Màn hình: Đến `(8) Đánh giá mô hình`; chỉ dòng `test` trong bảng của từng mô hình và bảng kết quả từng lớp.*

Notebook nạp lại checkpoint đã chọn rồi đánh giá train, validation và test bằng preprocessing xác định. Bảng này giúp đọc kết quả cuối mà không chịu ảnh hưởng của augmentation ngẫu nhiên khi train.

Trên test, MobileNet đạt accuracy 92,37% và macro-F1 92,53%. ViT đạt accuracy 94,50% và macro-F1 94,63%. Macro-F1 là trung bình F1 của sáu lớp, giúp chúng ta đọc kết quả theo từng lớp với trọng số bằng nhau.

Bảng phía dưới còn có Precision, Recall và F1 của từng lớp. Khi nhận xét mô hình, nhóm đọc cả bảng này và ma trận nhầm lẫn để thấy lớp nào còn khó.

### (9) So sánh mô hình · 6:00–6:40

*Màn hình: Đến `(9) So sánh mô hình`; chỉ cột `macro_f1`, `parameters` và `training_seconds`.*

Bảng so sánh gom kết quả của hai checkpoint trên cùng 3.000 ảnh test. ViT có macro-F1 cao hơn, đồng thời có số tham số lớn hơn: khoảng 85,8 triệu so với khoảng 1,5 triệu của MobileNet.

Thời gian huấn luyện ghi nhận của ViT cũng dài hơn. Vì vậy, bảng này cho thấy cả chất lượng dự đoán lẫn chi phí mô hình. Kết luận phù hợp ở đây là ViT dẫn đầu về macro-F1 trong lần chạy seed 42; một seed chưa cho biết độ ổn định ở những lần chạy khác.

### (10) Phân tích mẫu sai · 6:40–7:20

*Màn hình: Đến `(10) Phân tích mẫu sai`; dừng ở lưới ảnh sai của ViT. Khi nói đến cặp nhầm, trỏ lại ma trận ở mục `(8)` nếu cần.*

Notebook chọn các ảnh dự đoán sai có độ tự tin cao nhất và hiển thị đúng crop mà mô hình nhận, kèm nhãn thật và nhãn dự đoán.

Một cặp nhầm đáng chú ý là glacier sang mountain. Với ViT, có 51 trong số 553 ảnh glacier bị xếp sang mountain. Lưới ảnh sai giúp nhóm xem lại những đặc điểm cảnh xuất hiện trong các dự đoán này.

Độ tự tin cao vẫn có thể đi cùng dự đoán sai. Vì vậy, nhóm dùng confidence để chọn mẫu kiểm tra, còn việc đọc lỗi vẫn dựa vào ảnh, nhãn thật và ma trận nhầm lẫn.

### (11) Giải thích bằng Grad-CAM và kết luận · 7:20–8:10

*Màn hình: Đến `(11) Giải thích bằng Grad-CAM và kết luận`; chỉ ảnh crop và heatmap, rồi dừng ở phần kết luận tự động cuối notebook.*

Phần cuối sử dụng Grad-CAM cho MobileNet tại lớp đặc trưng cuối. Heatmap được chồng lên đúng ảnh crop, cho thấy vùng liên quan đến lớp mà mô hình đang dự đoán. Bản đồ này giúp quan sát phản ứng của mô hình, không phải mặt nạ phân đoạn đối tượng.

Từ các bước vừa trình bày, nhóm trả lời được hai câu hỏi ban đầu: fine-tuning cải thiện validation macro-F1 của cả hai mô hình; trên test, ViT đạt macro-F1 cao nhất là 94,63%.

Notebook cũng ghi rõ giới hạn của một lần chạy và việc hash pixel chưa bao quát ảnh gần trùng. Em cảm ơn thầy cô và các bạn đã theo dõi phần trình bày về Image.

## Text

Nguồn duy nhất: [sentimentanalysis.ipynb](../ipynb/text/sentimentanalysis.ipynb). Kịch bản đi theo bốn mục chính của notebook này. Những quy tắc kế thừa từ EDA được trình bày tại mục 2, đúng vị trí của chúng trong notebook.

### 1. Thiết lập môi trường & Nạp dữ liệu · 0:00–0:55

*Màn hình: Mở đầu notebook, sau đó đến mục `1. Thiết lập môi trường & Nạp dữ liệu`; chỉ tên ba pipeline và bảng đếm nhãn.*

Em chào thầy cô và các bạn. Em đại diện nhóm SlightSeek trình bày notebook phân loại cảm xúc tiếng Việt trên VLSP phiên bản 5.

Mỗi văn bản thuộc một trong ba nhãn: âm một là tiêu cực, không là trung lập và dương một là tích cực. Nhóm chạy ba pipeline trên hai phiên bản dữ liệu Base và Augmented, tạo thành sáu cấu hình để so sánh trên cùng tập test.

Ở bước nạp dữ liệu, Base có 5.100 dòng, Augmented có 10.149 dòng và Test có 1.050 dòng. Test có 350 câu cho mỗi nhãn. Notebook thiết lập seed 42 và môi trường GPU T4 cho phần huấn luyện các mô hình học sâu.

### 2. Chuẩn bị & Xử lý dữ liệu thuần túy · 0:55–2:50

*Màn hình: Đến mục `2. Chuẩn bị & Xử lý dữ liệu thuần túy`; chỉ `normalize_text`, bảng audit, bảng số mẫu của các split và phần tạo ba biểu diễn.*

Bước xử lý chung chuẩn hóa Unicode NFC và gộp khoảng trắng. Văn bản vẫn giữ phủ định, teencode, emoticon và dấu câu. Đây là cách xử lý tối thiểu được notebook sử dụng để giữ lại những tín hiệu có thể liên quan đến cảm xúc.

Sau đó, nhóm kiểm tra bản sao dư, văn bản có nhãn mâu thuẫn và các dòng giao với test. Bảng audit ghi nhận 23 dòng Base và 33 dòng Augmented có nội dung giao với test. Những trường hợp cần loại được xử lý trước khi chia tập huấn luyện và validation.

Mỗi phiên bản được chia phân tầng theo tỷ lệ 80/20. Sau xử lý và chia tập, Base có 4.033 mẫu train cùng 1.009 mẫu validation; Augmented có 7.982 mẫu train cùng 1.996 mẫu validation. Cả sáu cấu hình tiếp tục dùng chung 1.050 mẫu test.

Tiếp theo là ba cách tạo đầu vào. TF-IDF dùng chữ thường và tối đa 20.000 đặc trưng. Nhánh CBOW tách từ bằng PyVi, dựng vocabulary riêng giới hạn 10.000 từ và giữ tối đa 300 từ mỗi câu. PhoBERT giữ hoa/thường, tách từ bằng RDRSegmenter rồi mã hóa với giới hạn 256 token.

TF-IDF và vocabulary được fit riêng trên train của từng phiên bản. Lần chạy này thiếu lineage, tức ánh xạ từ câu tăng cường về câu gốc. Vì vậy, notebook kiểm tra trùng văn bản nhưng vẫn ghi nhận giới hạn về các câu gần trùng giữa train và validation.

### 3. Xây dựng & Huấn luyện 3 Pipeline · 2:50–5:25

*Màn hình: Đến mục `3. Xây dựng & Huấn luyện 3 Pipeline`; lần lượt chỉ phần TF-IDF, lớp `CBOWCNNBiLSTM`, cấu hình PhoBERT, rồi các đường học ở cuối mục.*

Pipeline thứ nhất là TF-IDF cộng LinearSVC. Văn bản được biểu diễn bằng từ đơn và cụm hai từ, rồi đưa trực tiếp ma trận thưa vào bộ phân loại tuyến tính. Giới hạn đầu vào là 20.000 đặc trưng. LinearSVC fit một lần nên không có đường học theo epoch như hai mạng nơ-ron ở phía sau.

Pipeline thứ hai là CBOW cộng CNN và BiLSTM. Các từ được ánh xạ thành embedding, đi qua lớp tích chập một chiều có 128 kênh và kernel bằng 3, rồi qua BiLSTM với 64 chiều cho mỗi hướng. Phần tổng hợp chuỗi sử dụng độ dài thật để xử lý padding, sau đó qua Dropout 0,5 và lớp phân loại ba nhãn.

Embedding của nhánh này được phép học tiếp và được tạo độc lập cho từng lượt chạy. CNN cộng BiLSTM huấn luyện tối đa 15 epoch, dừng sớm nếu validation macro-F1 không cải thiện trong bốn epoch liên tiếp.

Pipeline thứ ba là PhoBERT-base-v2. Nhóm nạp mô hình pretrained, thêm đầu phân loại ba nhãn rồi fine-tune. Cấu hình dùng effective batch 32, tối đa sáu epoch và patience bằng hai. Checkpoint được chọn bằng validation macro-F1.

Mỗi pipeline đều chạy riêng trên Base và Augmented. Khi đọc đường học, em chú ý vị trí checkpoint được chọn và khoảng cách giữa train với validation. Trong output này, CNN cộng BiLSTM chọn epoch 5 cho Base và epoch 13 cho Augmented; hai lượt PhoBERT đều chọn epoch 5.

Như vậy, đến cuối mục 3, nhóm đã có sáu cấu hình được huấn luyện. Phần tiếp theo sẽ nạp lại chúng để đánh giá trên cùng tập test.

### 4. Đánh giá đầy đủ, Phân tích lỗi, Giải thích & Kết luận · 5:25–8:30

*Màn hình: Đi theo thứ tự output trong mục 4: kết quả từng mô hình và ma trận nhầm lẫn → bảng tổng hợp → bảng chênh lệch Base/Augmented → mẫu sai → các hình giải thích → kết luận cuối.*

Ở phần đánh giá, nhóm dùng macro-F1 để lấy trung bình F1 của ba lớp với trọng số bằng nhau. Các cấu hình đều được chấm trên 1.050 câu test đã giữ riêng.

Trong bảng tổng hợp, PhoBERT trên Base có kết quả tốt nhất: macro-F1 là 78,44% và accuracy là 78,48%. Trên Base, TF-IDF cộng LinearSVC đạt macro-F1 69,38%, còn CBOW cộng CNN và BiLSTM đạt 67,29%.

Bảng chênh lệch ngay sau đó trả lời câu hỏi về dữ liệu tăng cường. So với Base, macro-F1 của Augmented giảm 0,85 điểm phần trăm với LinearSVC, giảm 1,36 điểm với CNN cộng BiLSTM và giảm 0,40 điểm với PhoBERT. Kết quả này cho thấy Augmented chưa cải thiện chất lượng trên test trong lần chạy đang trình bày.

Tiếp theo, em đọc ma trận nhầm lẫn và bảng mẫu sai. Hàng của ma trận là nhãn thật, cột là nhãn dự đoán. Với PhoBERT Augmented, notebook ghi nhận 229 câu sai. Trong số các câu trung lập, có 61 câu bị dự đoán thành tiêu cực và 48 câu thành tích cực.

Một ví dụ ở bảng mẫu sai là câu “1280 vẫn ngon hơn.” Câu này mang nhãn tiêu cực trong dữ liệu, nhưng PhoBERT Augmented dự đoán tích cực. Đây là mẫu cần đọc lại trong ngữ cảnh so sánh để hiểu sự khác biệt giữa nhãn và dự đoán.

Phần giải thích sử dụng hai cách. Với LinearSVC, nhóm xem trọng số đặc trưng theo từng lớp và đóng góp của đặc trưng trong một câu cụ thể. Những trọng số này phản ánh điểm quyết định của bộ phân loại.

Với PhoBERT, notebook bỏ lần lượt từng từ trong một số câu rồi đo thay đổi xác suất của lớp dự đoán ban đầu. Giá trị dương trên hình nghĩa là từ đó đang hỗ trợ lớp đang được xét trong phép thử xóa từ. Hình giúp nhóm quan sát dự đoán trên câu cụ thể; kết quả phụ thuộc ngữ cảnh của câu.

Kết luận của notebook là PhoBERT Base dẫn đầu sáu cấu hình trong lần chạy seed 42. Việc tăng số mẫu bằng phiên bản Augmented hiện có chưa mang lại cải thiện trên test. Giới hạn còn lại là một seed và thiếu lineage của dữ liệu tăng cường. Em cảm ơn thầy cô và các bạn đã theo dõi phần trình bày về Text.

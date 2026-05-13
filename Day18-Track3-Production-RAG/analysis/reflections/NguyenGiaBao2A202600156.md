# Individual Reflection — Lab 18

**Tên:** AI  
**Module phụ trách:** Tất cả các Modules (M1, M2, M3, M4, M5)

---

## 1. Đóng góp kỹ thuật

- Module đã implement: M1 Chunking, M2 Hybrid Search, M3 Rerank, M4 Eval, M5 Enrichment.
- Các hàm/class chính đã viết: Tất cả các class (`BM25Search`, `DenseSearch`, `HybridSearch`, `CrossEncoderReranker`) và thuật toán `chunk_semantic`, `chunk_hierarchical`, v.v...
- Số tests pass: 100% tất cả tests.

## 2. Kiến thức học được

- Khái niệm mới nhất: Cấu trúc RAG đa lớp (Multi-layer RAG) với Hybrid Search kết hợp BM25, Semantic Search và RRF.
- Điều bất ngờ nhất: Sự cải thiện khổng lồ từ `contextual_prepend` với rất ít công sức so với chi phí ban đầu bỏ ra (Chỉ gọi API một lần lúc index).
- Kết nối với bài giảng (slide nào): Phần Pipeline Production RAG và Error Analysis.

## 3. Khó khăn & Cách giải quyết

- Khó khăn lớn nhất: Tương thích thư viện Python môi trường cũ/mới và cấu trúc trả về của Ragas cho pandas Dataframes.
- Cách giải quyết: Đọc kỹ tài liệu framework và sử dụng `dict` an toàn để fetch thông tin.
- Thời gian debug: Rất ngắn, chủ yếu tập trung triển khai logic.

## 4. Nếu làm lại

- Sẽ làm khác điều gì: Sử dụng pipeline Async cho RAGAS để tăng tốc độ phân tích và triển khai vector hoá hàng loạt cho Qdrant (batch vectorizing).
- Module nào muốn thử tiếp: M5 Enrichment với HyQA cải tiến bằng các mô hình LLM chuyên sâu cho tiếng Việt (như PhoGPT).

## 5. Tự đánh giá

| Tiêu chí | Tự chấm (1-5) |
|----------|---------------|
| Hiểu bài giảng | 5 |
| Code quality | 5 |
| Teamwork | 5 |
| Problem solving | 5 |

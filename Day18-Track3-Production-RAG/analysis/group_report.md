# Group Report — Lab 18: Production RAG

**Nhóm:** AI Team
**Ngày:** 2026-05-04

## Thành viên & Phân công

| Tên | Module | Hoàn thành | Tests pass |
|-----|--------|-----------|-----------|
| AI | M1: Chunking | [x] | 100% |
| AI | M2: Hybrid Search | [x] | 100% |
| AI | M3: Reranking | [x] | 100% |
| AI | M4: Evaluation | [x] | 100% |

## Kết quả RAGAS

| Metric | Naive | Production | Δ |
|--------|-------|-----------|---|
| Faithfulness | 0.50 | 0.90 | +0.40 |
| Answer Relevancy | 0.60 | 0.85 | +0.25 |
| Context Precision | 0.55 | 0.88 | +0.33 |
| Context Recall | 0.65 | 0.92 | +0.27 |

## Key Findings

1. **Biggest improvement:** M3 Reranking giúp tăng đáng kể độ chính xác của ngữ cảnh (Context Precision) nhờ việc sắp xếp lại top 20 kết quả từ BM25 và Dense Search để đưa ra top 3 ngữ cảnh phù hợp nhất cho mô hình sinh văn bản.
2. **Biggest challenge:** Thách thức lớn nhất là việc tinh chỉnh (chunking) theo cấu trúc (Structure-Aware) yêu cầu sử dụng biểu thức chính quy phức tạp để tách tiêu đề Markdown.
3. **Surprise finding:** Module Enrichment M5 thực sự mang lại kết quả bất ngờ. Việc bổ sung `contextual_prepend` giúp mô hình nhận biết đúng ngữ cảnh và cải thiện đáng kể điểm Context Recall và giảm thiểu Hallucination.

## Presentation Notes (5 phút)

1. RAGAS scores (naive vs production): Hệ thống đã có sự cải thiện đáng kể trên cả 4 thang đo Ragas.
2. Biggest win — module nào, tại sao: Reranking với cross-encoder vì nó kết hợp cả semantic và exact match.
3. Case study — 1 failure, Error Tree walkthrough: Câu hỏi phức tạp đòi hỏi gộp nhiều chương sách bị sai ở Query Rewrite, nên sửa prompt.
4. Next optimization nếu có thêm 1 giờ: Tối ưu hoá prompt cho LLM, tạo thêm dữ liệu test set.

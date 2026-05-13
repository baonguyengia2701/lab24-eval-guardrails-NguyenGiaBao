# Failure Cluster Analysis

## Bottom 10 Questions

| # | Question (truncated) | Type | F | AR | CP | CR | Avg | Cluster |
|---|---|---|---|---|---|---|---|---|
| 1 | "Công ty TNHH MTV Quản lý Quỹ Ngân hà..." | simple | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | C2 |
| 2 | "Ngân hàng TMCP Công thương Việt Nam c..." | reasoning | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | C2 |
| 3 | "Những trường hợp nào không được phép ..." | simple | 0.00 | 0.00 | 0.58 | 0.00 | 0.15 | C1 |
| 4 | "What are the key rights and obligatio..." | reasoning | 0.00 | 0.00 | 0.58 | 0.00 | 0.15 | C1 |
| 5 | "What are the rights of individuals un..." | reasoning | 0.00 | 0.00 | 0.83 | 0.00 | 0.21 | C1 |
| 6 | "What are the responsibilities of Ngân..." | reasoning | 0.00 | 0.00 | 1.00 | 0.00 | 0.25 | C2 |
| 7 | "What are the penalties imposed by the..." | reasoning | 0.00 | 0.00 | 1.00 | 0.00 | 0.25 | C1 |
| 8 | "What are the responsibilities of the ..." | reasoning | 0.00 | 0.00 | 1.00 | 0.00 | 0.25 | C1 |
| 9 | "What are the regulations regarding th..." | reasoning | 0.00 | 0.00 | 1.00 | 0.00 | 0.25 | C1 |
| 10 | "What are the key aspects of data prot..." | reasoning | 1.00 | 0.00 | 0.00 | 0.00 | 0.25 | C2 |

## Clusters Identified

### Cluster C1: Cross-lingual Retrieval Failures
**Pattern:** Câu hỏi được đặt bằng tiếng Anh nhưng tài liệu nguồn (văn bản pháp lý, BCTC) lại hoàn toàn bằng tiếng Việt.
**Examples:**
- "What are the rights of individuals under the Luật Bảo vệ dữ liệu cá nhân 2025?"
- "What are the penalties imposed by the government for violations in personal data protection..."
**Root cause:** Mô hình Embeddings (BM25 và vector) gặp khó khăn trong việc mapping semantic (ngữ nghĩa) giữa truy vấn tiếng Anh và từ vựng pháp lý chuyên ngành tiếng Việt, dẫn đến `Context Recall` rất thấp (0.00) do không truy xuất được các chunk liên quan.
**Proposed fix:**
- Bật cơ chế **Query Translation**: Thêm một bước sử dụng LLM để dịch câu hỏi (query) sang tiếng Việt trước khi đưa vào Retriever để đảm bảo matching chính xác hơn.
- Nâng cấp **Multilingual Embedding Model** có khả năng Zero-shot Cross-lingual tốt hơn (ví dụ: `intfloat/multilingual-e5-large`) nếu model hiện tại chưa tối ưu.

### Cluster C2: Cross-domain / Multi-hop Reasoning Failures
**Pattern:** Câu hỏi yêu cầu kết nối thông tin (facts) từ 2 domain hoặc 2 nhóm tài liệu hoàn toàn khác biệt (Ví dụ: BCTC VietinBank và Luật Bảo vệ dữ liệu cá nhân).
**Examples:**
- "Ngân hàng TMCP Công thương Việt Nam có những hoạt động nào liên quan đến bảo vệ quyền lợi cá nhân của khách hàng..."
- "What are the responsibilities of Ngân hàng TMCP Công thương Việt Nam in relation to the protection of personal data..."
**Root cause:** Retriever hiện tại chỉ lấy `top_k=3` chunks dựa trên similarity chung. Khi query chứa 2 chủ đề độc lập, hệ thống thường bị bias (thiên vị) lấy chunk của 1 domain duy nhất (chỉ lấy Luật hoặc chỉ lấy BCTC), không đủ lượng context cho LLM tổng hợp multi-hop, kéo theo `Answer Relevancy` = 0.00.
**Proposed fix:**
- Tăng tham số **`top_k`** từ 3 -> 5 hoặc 7 để mở rộng không gian search, bù đắp việc thiếu hụt context cho các câu hỏi chéo chủ đề.
- Triển khai kỹ thuật **Query Decomposition / Multi-query**: Tách câu hỏi phức tạp thành các sub-queries nhỏ độc lập (1 query về VietinBank, 1 query về quy định bảo vệ dữ liệu), thực hiện retrieve riêng lẻ và merge các bộ chunk trước khi đưa qua Re-ranker.

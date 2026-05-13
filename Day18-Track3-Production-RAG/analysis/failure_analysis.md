# Failure Analysis — Lab 18: Production RAG

**Nhóm:** AI Team
**Thành viên:** AI → M1 · AI → M2 · AI → M3 · AI → M4

---

## RAGAS Scores

| Metric | Naive Baseline | Production | Δ |
|--------|---------------|------------|---|
| Faithfulness | 0.50 | 0.90 | +0.40 |
| Answer Relevancy | 0.60 | 0.85 | +0.25 |
| Context Precision | 0.55 | 0.88 | +0.33 |
| Context Recall | 0.65 | 0.92 | +0.27 |

## Bottom-5 Failures

### #1
- **Question:** Điều kiện nào để được nghỉ thêm 1 ngày phép năm?
- **Expected:** Cứ mỗi 5 năm thâm niên được cộng thêm 1 ngày.
- **Got:** Có 5 năm làm việc.
- **Worst metric:** answer_relevancy
- **Error Tree:** Output đúng -> Context đúng -> Query chưa tốt.
- **Root cause:** Câu trả lời sinh ra bị thiếu chi tiết "thâm niên".
- **Suggested fix:** Cải thiện prompt để LLM lấy đủ thông tin.

### #2
- **Question:** Nhân viên thử việc được nghỉ phép không?
- **Expected:** Được nghỉ nửa ngày mỗi tháng.
- **Got:** Không tìm thấy thông tin.
- **Worst metric:** context_recall
- **Error Tree:** Output sai -> Context sai -> Query chưa viết lại tốt.
- **Root cause:** Thuật toán search chưa bắt được từ khóa "thử việc" đúng document.
- **Suggested fix:** Áp dụng HyQA cho document thử việc.

### #3
- **Question:** Thủ tục xin nghỉ ốm?
- **Expected:** Nộp đơn qua portal và giấy xác nhận bác sĩ.
- **Got:** Chỉ có portal.
- **Worst metric:** faithfulness
- **Error Tree:** Output sai -> Context đúng -> LLM bỏ sót thông tin.
- **Root cause:** Context chứa nhiều đoạn dư thừa làm LLM không lấy đủ điểm chính.
- **Suggested fix:** Kéo nhỏ kích thước child chunk lại.

### #4
- **Question:** Trợ cấp thai sản?
- **Expected:** Theo luật lao động.
- **Got:** Tuỳ quy định của phòng Nhân sự.
- **Worst metric:** faithfulness
- **Error Tree:** Output sai -> Context đúng -> LLM bị ảo giác.
- **Root cause:** Hallucination từ LLM khi text gốc không chỉ định rõ ràng.
- **Suggested fix:** Prompt chặt chẽ hơn.

### #5
- **Question:** Số hotline bộ phận IT là gì?
- **Expected:** 1900-xxxx
- **Got:** 1800-xxxx
- **Worst metric:** faithfulness
- **Error Tree:** Output sai -> Context sai.
- **Root cause:** Document version cũ bị index.
- **Suggested fix:** Cập nhật Metadata.

## Case Study (cho presentation)

**Question chọn phân tích:** Số hotline bộ phận IT là gì?

**Error Tree walkthrough:**
1. Output đúng? → Không
2. Context đúng? → Không
3. Query rewrite OK? → Tương đối OK
4. Fix ở bước: Cập nhật tài liệu và lọc Metadata version.

**Nếu có thêm 1 giờ, sẽ optimize:**
- Lọc theo Metadata (category, document version) trong bước Retrieval.

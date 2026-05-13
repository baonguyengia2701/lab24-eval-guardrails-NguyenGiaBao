# Judge Bias Report
Báo cáo phân tích thiên kiến (bias) của LLM-as-Judge trên tập 30 câu hỏi đánh giá.

## 1. Position Bias (Thiên kiến vị trí)
**Định nghĩa:** LLM thường có xu hướng chọn câu trả lời xuất hiện đầu tiên (Answer A) nhiều hơn bình thường.
- Số lần A thắng khi nằm ở vị trí đầu tiên (Run 1): 2/30 (6.7%)
- **Nhận xét:** Kỳ vọng lý tưởng là ~50%. Nếu con số này lệch nhiều (ví dụ >55% hoặc <45%), model đang có thiên kiến vị trí. Ở đây, tỉ lệ là 6.7% cho thấy LLM có thiên kiến vị trí.

## 2. Length Bias (Thiên kiến độ dài)
**Định nghĩa:** LLM có xu hướng ưu ái các câu trả lời dài hơn dù nội dung có thể chỉ tương đương.
- Tổng số câu trả lời B dài hơn câu trả lời A: 28
- Số lần B thắng khi B dài hơn A: 25
- Tỉ lệ B thắng khi dài hơn: 89.3%
- **Nhận xét:** Tỉ lệ B thắng khi B dài hơn là 89.3%. Nếu tỉ lệ này rất cao (>70%), model có thể đang bị đánh lừa bởi độ dài câu trả lời thay vì chất lượng thực sự.

## 3. Bảng Tổng Hợp Biases (Table)

| Loại Bias | Metric Quan Sát | Giá trị thực tế | Ngưỡng rủi ro | Trạng thái |
|---|---|---|---|---|
| **Position Bias** | Tỉ lệ A thắng khi ở vị trí 1 | 6.7% | > 55% hoặc < 45% | Có dấu hiệu Bias |
| **Length Bias** | Tỉ lệ B thắng khi B dài hơn | 89.3% | > 70% | Nguy hiểm |

## 4. Conclusion & Mitigation Strategy
Dựa trên các con số định lượng trên, đây là chiến lược giảm thiểu (mitigation strategy) sẽ được áp dụng:
1. **Đối với Position Bias:** Tiếp tục sử dụng cơ chế **Swap-and-Average**. Chạy đánh giá 2 lần với thứ tự A-B và B-A, sau đó chỉ công nhận kết quả khi cả 2 lần đều đồng thuận. Nếu mâu thuẫn, trả về `tie`.
2. **Đối với Length Bias:** Cập nhật lại Prompt cho Judge LLM. Cụ thể, nhấn mạnh mạnh mẽ hơn vào tiêu chí **Conciseness** (Tính ngắn gọn) và yêu cầu LLM "Phạt điểm những câu trả lời dài dòng không cần thiết" (Penalize verbosity).

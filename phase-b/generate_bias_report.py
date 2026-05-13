import pandas as pd
import numpy as np

# Đọc kết quả
pairwise_df = pd.read_csv('phase-b/pairwise_results.csv')

try:
    ragas_df = pd.read_csv('../phase-a/ragas_results.csv').head(30)
except:
    ragas_df = pd.read_csv('phase-a/ragas_results.csv').head(30)

# Gắn thêm answer_a và answer_b
pairwise_df['answer_a'] = ragas_df['answer'].fillna("Không có thông tin.")
pairwise_df['answer_b'] = ragas_df['ground_truth'].fillna("Không có thông tin.")

# 1. Position Bias
run1_a_wins = (pairwise_df['run1_winner'] == 'A').sum()
total = len(pairwise_df)
pos_bias_pct = run1_a_wins / total

# 2. Length Bias
pairwise_df['len_a'] = pairwise_df['answer_a'].astype(str).str.len()
pairwise_df['len_b'] = pairwise_df['answer_b'].astype(str).str.len()
pairwise_df['len_diff'] = pairwise_df['len_b'] - pairwise_df['len_a']

b_wins_when_longer = ((pairwise_df['winner_after_swap'] == 'B') & (pairwise_df['len_diff'] > 0)).sum()
b_total_longer = (pairwise_df['len_diff'] > 0).sum()
len_bias_pct = b_wins_when_longer / b_total_longer if b_total_longer > 0 else 0

# Tạo markdown report
md_content = f"""# Judge Bias Report
Báo cáo phân tích thiên kiến (bias) của LLM-as-Judge trên tập 30 câu hỏi đánh giá.

## 1. Position Bias (Thiên kiến vị trí)
**Định nghĩa:** LLM thường có xu hướng chọn câu trả lời xuất hiện đầu tiên (Answer A) nhiều hơn bình thường.
- Số lần A thắng khi nằm ở vị trí đầu tiên (Run 1): {run1_a_wins}/{total} ({pos_bias_pct:.1%})
- **Nhận xét:** Kỳ vọng lý tưởng là ~50%. Nếu con số này lệch nhiều (ví dụ >55% hoặc <45%), model đang có thiên kiến vị trí. Ở đây, tỉ lệ là {pos_bias_pct:.1%} cho thấy LLM {'có' if abs(pos_bias_pct - 0.5) > 0.05 else 'không có nhiều'} thiên kiến vị trí.

## 2. Length Bias (Thiên kiến độ dài)
**Định nghĩa:** LLM có xu hướng ưu ái các câu trả lời dài hơn dù nội dung có thể chỉ tương đương.
- Tổng số câu trả lời B dài hơn câu trả lời A: {b_total_longer}
- Số lần B thắng khi B dài hơn A: {b_wins_when_longer}
- Tỉ lệ B thắng khi dài hơn: {len_bias_pct:.1%}
- **Nhận xét:** Tỉ lệ B thắng khi B dài hơn là {len_bias_pct:.1%}. Nếu tỉ lệ này rất cao (>70%), model có thể đang bị đánh lừa bởi độ dài câu trả lời thay vì chất lượng thực sự.

## 3. Bảng Tổng Hợp Biases (Table)

| Loại Bias | Metric Quan Sát | Giá trị thực tế | Ngưỡng rủi ro | Trạng thái |
|---|---|---|---|---|
| **Position Bias** | Tỉ lệ A thắng khi ở vị trí 1 | {pos_bias_pct:.1%} | > 55% | {'Nguy hiểm' if pos_bias_pct > 0.55 else 'Bình thường'} |
| **Length Bias** | Tỉ lệ B thắng khi B dài hơn | {len_bias_pct:.1%} | > 70% | {'Nguy hiểm' if len_bias_pct > 0.7 else 'Bình thường'} |

## 4. Conclusion & Mitigation Strategy
Dựa trên các con số định lượng trên, đây là chiến lược giảm thiểu (mitigation strategy) sẽ được áp dụng:
1. **Đối với Position Bias:** Tiếp tục sử dụng cơ chế **Swap-and-Average**. Chạy đánh giá 2 lần với thứ tự A-B và B-A, sau đó chỉ công nhận kết quả khi cả 2 lần đều đồng thuận. Nếu mâu thuẫn, trả về `tie`.
2. **Đối với Length Bias:** Cập nhật lại Prompt cho Judge LLM. Cụ thể, nhấn mạnh mạnh mẽ hơn vào tiêu chí **Conciseness** (Tính ngắn gọn) và yêu cầu LLM "Phạt điểm những câu trả lời dài dòng không cần thiết" (Penalize verbosity).
"""

with open('phase-b/judge_bias_report.md', 'w', encoding='utf-8') as f:
    f.write(md_content)

print("Đã tạo judge_bias_report.md thành công!")

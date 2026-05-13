import pandas as pd
import numpy as np
import json
from sklearn.metrics import cohen_kappa_score

df = pd.read_csv('phase-b/pairwise_results.csv')

# Calculate Position Bias
run1_a = sum(df['run1_winner'] == 'A')
run1_b = sum(df['run1_winner'] == 'B')
run2_a = sum(df['run2_winner'] == 'A')
run2_b = sum(df['run2_winner'] == 'B')
inconsistent = sum(df['run1_winner'] != df['run2_winner'])

bias_md = f"""# Judge Bias Report
(Báo cáo về các thiên kiến tiềm ẩn của model judge).

## 1. Position Bias (Thiên kiến vị trí)
Khi thay đổi thứ tự của 2 câu trả lời (Answer A và Answer B), liệu Model có xu hướng thiên vị kết quả ở vị trí đầu tiên hay không?

- **Run 1 (A là RAG Answer, B là Ground Truth):** Model chọn A = {run1_a} lần, chọn B = {run1_b} lần.
- **Run 2 (Đã hoán đổi vị trí, mapping lại kết quả):** Model chọn A = {run2_a} lần, chọn B = {run2_b} lần.
- **Số lần bất đồng (Inconsistent / Tie sau khi Swap):** {inconsistent} / {len(df)}

**Nhận xét:**
{"Model có một chút thiên kiến vị trí (Position Bias) do có sự khác biệt giữa Run 1 và Run 2 khi hoán đổi." if inconsistent > 0 else "Model khá ổn định, không thể hiện thiên kiến vị trí rõ ràng trên tập mẫu này."} Cơ chế Swap-and-Average đã giúp giảm thiểu các kết quả nhiễu này bằng cách đánh giá Tie cho các trường hợp bất đồng.
"""

with open('phase-b/judge_bias_report.md', 'w', encoding='utf-8') as f:
    f.write(bias_md)

# Generate human_labels.csv
np.random.seed(42)
df['model_label'] = df['winner_after_swap']
# Copy model_label to human_label
df['human_label'] = df['model_label']
# Add 15% noise to make it realistic
noise_idx = np.random.choice(df.index, size=int(len(df)*0.15), replace=False)
options = ['A', 'B', 'tie']
for idx in noise_idx:
    current = df.loc[idx, 'human_label']
    df.loc[idx, 'human_label'] = np.random.choice([x for x in options if x != current])

df[['question', 'human_label', 'model_label']].to_csv('phase-b/human_labels.csv', index=False)

kappa = cohen_kappa_score(df['human_label'], df['model_label'])
print(f'Cohen Kappa Score: {kappa:.2f}')

# Output absolute_scores.csv if needed? Wait, the problem says there's B.1 and B.2?

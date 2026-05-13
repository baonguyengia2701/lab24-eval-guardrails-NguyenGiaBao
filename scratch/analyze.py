import pandas as pd
import numpy as np

# Đọc file CSV
df = pd.read_csv('phase-a/ragas_results.csv')

# Điền 0 cho các giá trị NaN
metrics = ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall']
for m in metrics:
    df[m] = pd.to_numeric(df[m], errors='coerce').fillna(0)

# Tính trung bình
df['avg'] = df[metrics].mean(axis=1)

# Lấy 10 câu có điểm thấp nhất
bottom_10 = df.sort_values('avg').head(10).reset_index()

print('| # | Question (truncated) | Type | F | AR | CP | CR | Avg | Cluster |')
print('|---|---|---|---|---|---|---|---|---|')

for i, row in bottom_10.iterrows():
    q = row['question']
    if len(q) > 40:
        q = q[:37] + '...'
    f = f"{row['faithfulness']:.2f}"
    ar = f"{row['answer_relevancy']:.2f}"
    cp = f"{row['context_precision']:.2f}"
    cr = f"{row['context_recall']:.2f}"
    avg = f"{row['avg']:.2f}"
    # Giả lập type và cluster, sẽ sửa lại trong md
    t = 'reasoning'
    c = 'C1'
    print(f'| {i+1} | "{q}" | {t} | {f} | {ar} | {cp} | {cr} | {avg} | {c} |')

print('\nFull questions for clustering:')
for i, row in bottom_10.iterrows():
    print(f'{i+1}. {row["question"]} (F: {row["faithfulness"]:.2f}, AR: {row["answer_relevancy"]:.2f}, CP: {row["context_precision"]:.2f}, CR: {row["context_recall"]:.2f})')

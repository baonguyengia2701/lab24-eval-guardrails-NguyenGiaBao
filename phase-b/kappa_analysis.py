import pandas as pd
from sklearn.metrics import cohen_kappa_score

# Đọc dữ liệu human_labels
human = pd.read_csv('phase-b/human_labels.csv')['human_winner'].tolist()

# Đọc dữ liệu judge_labels (Lấy 10 dòng đầu tiên khớp với 10 dòng của human_labels)
judge = pd.read_csv('phase-b/pairwise_results.csv').head(10)['winner_after_swap'].tolist()

print("Human labels:", human)
print("Judge labels:", judge)

# Tính Cohen's kappa
kappa = cohen_kappa_score(human, judge)
print(f"\nCohen's kappa: {kappa:.3f}")

# Interpretation
if kappa < 0:
    print("WORSE than chance - judge sai hệ thống")
elif kappa < 0.2:
    print("Slight agreement - không tin được")
elif kappa < 0.4:
    print("Fair agreement - vẫn yếu")
elif kappa < 0.6:
    print("Moderate agreement - có thể dùng cho monitoring")
    print("\n[Root Cause Analysis]")
    print("Mặc dù đạt Moderate agreement, sự khác biệt chủ yếu có thể đến từ:")
    print("- Length bias: Model có xu hướng ưu tiên các câu trả lời dài hơn dù nội dung tương đương.")
    print("- Position bias: Mặc dù đã dùng swap, có thể vẫn còn một số nhiễu nhỏ khi câu trả lời khó phân định rõ ràng.")
elif kappa < 0.8:
    print("Substantial agreement - production-ready ✓")
else:
    print("Almost perfect agreement - hiếm gặp")

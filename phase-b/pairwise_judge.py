import os
import json
import pandas as pd
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

JUDGE_PROMPT = PromptTemplate.from_template("""
You are an impartial evaluator. Compare two answers to the same question.

Question: {question}
Answer A: {answer_a}
Answer B: {answer_b}

Rate based on:
- Factual accuracy
- Relevance to question
- Conciseness

Output JSON only:
{{"winner": "A" or "B" or "tie", "reason": "..."}}
""")

def parse_judge_output(text):
    """Robust JSON parsing với fallback."""
    try:
        # Strip markdown code fences if any
        text = text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    except json.JSONDecodeError:
        return {"winner": "tie", "reason": "Parse error"}

def pairwise_judge_with_swap(question, ans1, ans2, judge_llm):
    """Swap-and-average for position bias mitigation."""
    results = []

    # Run 1: ans1 first, ans2 second
    prompt1 = JUDGE_PROMPT.format(
        question=question, answer_a=ans1, answer_b=ans2
    )
    out1 = judge_llm.invoke(prompt1)
    r1 = parse_judge_output(out1.content)
    results.append(r1)

    # Run 2: swap order
    prompt2 = JUDGE_PROMPT.format(
        question=question, answer_a=ans2, answer_b=ans1
    )
    out2 = judge_llm.invoke(prompt2)
    r2 = parse_judge_output(out2.content)
    
    # IMPORTANT: flip winner because order was swapped
    if r2.get('winner') == 'A':
        r2['winner'] = 'B'
    elif r2.get('winner') == 'B':
        r2['winner'] = 'A'
    results.append(r2)

    # Aggregate: both agree -> that. Disagree -> tie.
    winner1 = results[0].get('winner', 'tie')
    winner2 = results[1].get('winner', 'tie')
    
    if winner1 == winner2:
        final_winner = winner1
    else:
        final_winner = 'tie'
        
    return final_winner, winner1, winner2, results

def run_pairwise_evaluation():
    # Khởi tạo LLM Judge (dùng gpt-4o-mini hoặc gpt-4)
    judge_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
    
    # Đọc testset hoặc kết quả từ phase A
    # Sử dụng `answer` (RAG output) làm ans1, và `ground_truth` làm ans2
    try:
        df = pd.read_csv('../phase-a/ragas_results.csv')
    except:
        df = pd.read_csv('phase-a/ragas_results.csv')
    
    # Lấy ít nhất 30 questions
    df = df.head(30)
    
    results_data = []
    
    print(f"Bắt đầu đánh giá Pairwise Judge trên {len(df)} câu hỏi...")
    
    for i, row in df.iterrows():
        question = row['question']
        ans1 = row['answer']  # RAG answer
        ans2 = row['ground_truth']  # Ground truth answer
        
        # Nếu không có ground_truth, dùng chính câu hỏi làm câu trả lời cơ bản (hoặc bỏ qua)
        if pd.isna(ans2) or not str(ans2).strip():
            ans2 = "Không có thông tin."
            
        print(f"[{i+1}/{len(df)}] Evaluating: {question[:50]}...")
        
        final_winner, run1_winner, run2_winner, details = pairwise_judge_with_swap(
            question, ans1, ans2, judge_llm
        )
        
        results_data.append({
            'question': question,
            'winner_after_swap': final_winner,
            'run1_winner': run1_winner,
            'run2_winner': run2_winner
        })
        
    # Lưu kết quả
    results_df = pd.DataFrame(results_data)
    
    # Ensure directory exists
    os.makedirs('../phase-b', exist_ok=True)
    out_path = '../phase-b/pairwise_results.csv'
    try:
        results_df.to_csv(out_path, index=False, encoding='utf-8')
    except:
        results_df.to_csv('phase-b/pairwise_results.csv', index=False, encoding='utf-8')
        out_path = 'phase-b/pairwise_results.csv'
        
    print(f"Đã lưu kết quả vào {out_path}")
    
    # Thống kê nhanh
    print("\nThống kê kết quả (A = RAG Answer, B = Ground Truth, tie = Hòa):")
    print(results_df['winner_after_swap'].value_counts())

if __name__ == "__main__":
    run_pairwise_evaluation()

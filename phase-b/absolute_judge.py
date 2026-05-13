import os
import json
import pandas as pd
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

ABSOLUTE_PROMPT = PromptTemplate.from_template("""
Score the answer on 4 dimensions, each 1-5 scale:

1. Factual accuracy (1=many errors, 5=fully accurate)
2. Relevance (1=off-topic, 5=directly answers)
3. Conciseness (1=verbose, 5=appropriately brief)
4. Helpfulness (1=unclear, 5=actionable)

Question: {question}
Answer: {answer}

Output JSON only:
{{"accuracy": int, "relevance": int, "conciseness": int, "helpfulness": int, "overall": float}}
""")

def parse_judge_output(text):
    """Robust JSON parsing với fallback."""
    try:
        text = text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    except json.JSONDecodeError:
        return {"accuracy": 1, "relevance": 1, "conciseness": 1, "helpfulness": 1}

def absolute_score(question, answer, judge_llm):
    prompt = ABSOLUTE_PROMPT.format(question=question, answer=answer)
    out = judge_llm.invoke(prompt)
    parsed = parse_judge_output(out.content)
    # Compute overall as average if not provided
    if 'overall' not in parsed:
        dims = ['accuracy', 'relevance', 'conciseness', 'helpfulness']
        parsed['overall'] = sum(parsed.get(d, 1) for d in dims) / 4
    return parsed

def run_absolute_evaluation():
    judge_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
    
    try:
        df = pd.read_csv('../phase-a/ragas_results.csv')
    except:
        df = pd.read_csv('phase-a/ragas_results.csv')
    
    df = df.head(30)
    results_data = []
    
    print(f"Bắt đầu đánh giá Absolute Scoring trên {len(df)} câu hỏi...")
    
    for i, row in df.iterrows():
        question = row['question']
        answer = row['answer']
        
        print(f"[{i+1}/{len(df)}] Evaluating: {question[:50]}...")
        
        scores = absolute_score(question, answer, judge_llm)
        
        results_data.append({
            'question': question,
            'answer': answer,
            'accuracy': scores.get('accuracy', 1),
            'relevance': scores.get('relevance', 1),
            'conciseness': scores.get('conciseness', 1),
            'helpfulness': scores.get('helpfulness', 1),
            'overall': scores.get('overall', 1.0)
        })
        
    results_df = pd.DataFrame(results_data)
    
    os.makedirs('../phase-b', exist_ok=True)
    out_path = '../phase-b/absolute_scores.csv'
    try:
        results_df.to_csv(out_path, index=False, encoding='utf-8')
    except:
        results_df.to_csv('phase-b/absolute_scores.csv', index=False, encoding='utf-8')
        out_path = 'phase-b/absolute_scores.csv'
        
    print(f"Đã lưu kết quả vào {out_path}")
    
    print("\nThống kê điểm trung bình:")
    print(results_df[['accuracy', 'relevance', 'conciseness', 'helpfulness', 'overall']].mean())

if __name__ == "__main__":
    run_absolute_evaluation()

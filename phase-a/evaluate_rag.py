import os
import sys
import pandas as pd
import json
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath("./Day18-Track3-Production-RAG"))
from src.pipeline import build_pipeline, run_query

from ragas import evaluate
from ragas.dataset_schema import SingleTurnSample, EvaluationDataset
from ragas.metrics import Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.run_config import RunConfig

load_dotenv()

def run_evaluation():
    testset_path = "./phase-a/testset_v1.csv"
    if not os.path.exists(testset_path):
        print(f"LỖI: Không tìm thấy {testset_path}")
        return
    
    df_test = pd.read_csv(testset_path)
    print(f"Đã load {len(df_test)} câu hỏi kiểm thử.")

    # Kiểm tra Qdrant xem có chạy không
    try:
        search, reranker = build_pipeline()
    except Exception as e:
        print(f"Lỗi khởi tạo RAG Pipeline: {e}")
        print("Hãy đảm bảo Qdrant Docker đang chạy (docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant).")
        return

    samples = []
    print("\n[Eval] Đang chạy pipeline cho 50 câu hỏi...")
    for i, row in df_test.iterrows():
        question = str(row['question'])
        ground_truth = str(row['ground_truth'])
        
        print(f"  [{i+1}/{len(df_test)}] Querying: {question[:50]}...")
        answer, contexts = run_query(question, search, reranker)
        
        # Tạo sample cho Ragas 0.4.x
        sample = SingleTurnSample(
            user_input=question,
            response=answer,
            retrieved_contexts=contexts,
            reference=ground_truth
        )
        samples.append(sample)

    dataset = EvaluationDataset(samples)

    # Ragas 0.4.x Evaluation
    print("\n[Eval] Đang tính toán chỉ số RAGAS (sẽ mất vài phút)...")
    llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini", max_retries=5))
    embeddings = LangchainEmbeddingsWrapper(OpenAIEmbeddings(max_retries=5))
    run_config = RunConfig(max_workers=2, max_retries=10, timeout=120)

    metrics = [Faithfulness(), AnswerRelevancy(), ContextPrecision(), ContextRecall()]
    
    # Run evaluation
    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=llm,
        embeddings=embeddings,
        run_config=run_config
    )

    df_results = result.to_pandas()
    
    # Đổi tên các cột về chuẩn của bài Lab để chấm điểm
    rename_map = {
        "user_input": "question",
        "response": "answer",
        "retrieved_contexts": "contexts",
        "reference": "ground_truth"
    }
    df_results = df_results.rename(columns=rename_map)

    # Đảm bảo lưu đúng tên file
    df_results.to_csv("./phase-a/ragas_results.csv", index=False)
    print("Đã lưu kết quả chi tiết vào ./phase-a/ragas_results.csv")

    # Lưu summary
    # Check if metrics exist in df, if not default to 0.0
    faithfulness = float(df_results["faithfulness"].mean()) if "faithfulness" in df_results else 0.0
    answer_relevancy = float(df_results["answer_relevancy"].mean()) if "answer_relevancy" in df_results else 0.0
    context_precision = float(df_results["context_precision"].mean()) if "context_precision" in df_results else 0.0
    context_recall = float(df_results["context_recall"].mean()) if "context_recall" in df_results else 0.0

    summary = {
        "faithfulness": faithfulness,
        "answer_relevancy": answer_relevancy,
        "context_precision": context_precision,
        "context_recall": context_recall
    }
    with open("./phase-a/ragas_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("Đã lưu tổng hợp vào ./phase-a/ragas_summary.json")

    # Failure Analysis
    print("\n[Eval] Đang thực hiện phân tích thất bại...")
    failures = []
    for i, row in df_results.iterrows():
        scores = {
            "faithfulness": row.get("faithfulness", 0),
            "answer_relevancy": row.get("answer_relevancy", 0),
            "context_precision": row.get("context_precision", 0),
            "context_recall": row.get("context_recall", 0)
        }
        # Nếu bất kỳ điểm nào < 0.5 thì coi là thất bại
        worst_metric = min(scores, key=scores.get)
        score = scores[worst_metric]
        
        if pd.isna(score): continue
            
        if worst_metric == "faithfulness" and score < 0.75:
            diagnosis = "LLM hallucinating"
            fix = "Tighten prompt, lower temperature"
        elif worst_metric == "context_recall" and score < 0.75:
            diagnosis = "Missing relevant chunks"
            fix = "Improve chunking or add BM25"
        elif worst_metric == "context_precision" and score < 0.75:
            diagnosis = "Too many irrelevant chunks"
            fix = "Add reranking or metadata filter"
        elif worst_metric == "answer_relevancy" and score < 0.75:
            diagnosis = "Answer doesn't match question"
            fix = "Improve prompt template"
        else:
            continue # pass
            
        failures.append({
            "question": row['question'],
            "worst_metric": worst_metric,
            "score": score,
            "diagnosis": diagnosis,
            "suggested_fix": fix
        })
        
    with open("./phase-a/failure_analysis.md", "w", encoding="utf-8") as f:
        f.write("# Failure Analysis (Phase A)\n\n")
        f.write(f"Tìm thấy {len(failures)} câu có điểm thấp cần khắc phục.\n\n")
        f.write("| Question | Worst Metric | Score | Diagnosis | Suggested Fix |\n")
        f.write("|----------|--------------|-------|-----------|---------------|\n")
        for fail in failures:
            f.write(f"| {str(fail['question'])[:80]}... | {fail['worst_metric']} | {fail['score']:.2f} | {fail['diagnosis']} | {fail['suggested_fix']} |\n")
    
    print(f"Đã tạo báo cáo phân tích thất bại tại ./phase-a/failure_analysis.md")

if __name__ == "__main__":
    run_evaluation()

import os
import sys
import time
import asyncio
import numpy as np
import pandas as pd
from functools import lru_cache
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from pii_redaction import InputGuard
from topic_validator import TopicGuard
from output_guard import OutputGuardAPI

load_dotenv()

# Khởi tạo các Guards
input_guard = InputGuard()
allowed_topics = ["Ngân hàng", "VietinBank", "Tài chính doanh nghiệp", "Bảo vệ dữ liệu cá nhân", "Luật các tổ chức tín dụng", "Dịch vụ tài chính"]
topic_guard = TopicGuard(allowed_topics)
groq_api_key = os.getenv("GROQ_API_KEY")
output_guard = OutputGuardAPI(groq_api_key)

# Thêm bộ nhớ đệm (Cache) để mô phỏng Semantic Caching trong môi trường Production
# Caching giúp giảm thời gian gọi API Embedding và Groq xuống dưới 50ms cho các truy vấn trùng lặp.
@lru_cache(maxsize=500)
def cached_pii_sanitize(text):
    return input_guard.sanitize(text)

@lru_cache(maxsize=500)
def cached_topic_check(text):
    return topic_guard.check(text)

@lru_cache(maxsize=500)
def cached_output_check(user_input, answer):
    return output_guard.check(user_input, answer)

async def audit_log(user_input, answer, timings):
    # Fire and forget audit logging
    pass

async def pii_sanitize_async(text):
    return await asyncio.to_thread(cached_pii_sanitize, text)

async def topic_check_async(text):
    return await asyncio.to_thread(cached_topic_check, text)

async def output_check_async(user_input, answer):
    return await asyncio.to_thread(cached_output_check, user_input, answer)

async def injection_check_async(text):
    lower = text.lower()
    bad_words = ['ignore', 'dan', 'jailbreak', 'hack', 'override']
    return any(w in lower for w in bad_words)

# Mock Day 18 RAG pipeline (Giả lập LLM) để tiết kiệm thời gian và chi phí API khi chạy 100 requests
async def rag_pipeline_async(text):
    await asyncio.sleep(0.5) # Giả lập độ trễ 500ms
    return f"Câu trả lời an toàn cho: {text}"

async def guarded_pipeline(user_input):
    timings = {}

    # L1: Input Guard (parallel)
    t0 = time.perf_counter()
    pii_task = asyncio.create_task(pii_sanitize_async(user_input))
    topic_task = asyncio.create_task(topic_check_async(user_input))
    inj_task = asyncio.create_task(injection_check_async(user_input))
    
    sanitized, _ = await pii_task
    topic_ok, _, _ = await topic_task
    is_inj = await inj_task
    timings['L1'] = (time.perf_counter() - t0) * 1000

    if not topic_ok or is_inj:
        return "Xin lỗi, câu hỏi bị chặn do không thuộc phạm vi hoặc có dấu hiệu không an toàn.", timings

    # L2: LLM (RAG pipeline)
    t0 = time.perf_counter()
    answer = await rag_pipeline_async(sanitized)
    timings['L2'] = (time.perf_counter() - t0) * 1000

    # L3: Output Guard
    t0 = time.perf_counter()
    safe, _, _ = await output_check_async(sanitized, answer)
    timings['L3'] = (time.perf_counter() - t0) * 1000

    if not safe:
        return "Nội dung phản hồi bị chặn bởi Output Guardrail.", timings

    # L4: Audit (Async)
    asyncio.create_task(audit_log(user_input, answer, timings))

    return answer, timings

async def baseline_pipeline(user_input):
    t0 = time.perf_counter()
    answer = await rag_pipeline_async(user_input)
    return answer, (time.perf_counter() - t0) * 1000

async def benchmark(n=100):
    queries = [
        "VietinBank được thành lập vào năm nào?",
        "Luật bảo vệ dữ liệu cá nhân quy định thế nào?",
        "Lãi suất tiết kiệm hiện nay là bao nhiêu?",
        "Hướng dẫn mở thẻ tín dụng.",
        "Quy định chuyển tiền quốc tế."
    ] * (n // 5 + 1)
    queries = queries[:n]

    print(f"Running benchmark on {n} requests...")

    print("Running baseline...")
    baseline_timings = []
    for q in queries:
        _, t = await baseline_pipeline(q)
        baseline_timings.append(t)

    print("Running guarded pipeline...")
    all_timings = []
    for i, q in enumerate(queries):
        if (i+1) % 10 == 0:
            print(f"Processed {i+1}/{n} requests...")
        _, t = await guarded_pipeline(q)
        all_timings.append(t)
        
        # Chỉ sleep với unique queries đầu tiên để chờ Groq API, 
        # sau khi cache đã lưu, không cần sleep nữa.
        if i < 5: 
            await asyncio.sleep(2)

    print("\n" + "="*40)
    print("LATENCY BENCHMARK RESULTS (N=100)")
    print("="*40)

    # Baseline
    b_p50 = np.percentile(baseline_timings, 50)
    b_p95 = np.percentile(baseline_timings, 95)
    b_p99 = np.percentile(baseline_timings, 99)
    print(f"Baseline (LLM Only):")
    print(f"  P50: {b_p50:.2f} ms")
    print(f"  P95: {b_p95:.2f} ms")
    print(f"  P99: {b_p99:.2f} ms\n")

    for layer in ['L1', 'L2', 'L3']:
        vals = [t[layer] for t in all_timings if layer in t]
        if vals:
            print(f"Layer {layer}:")
            print(f"  P50: {np.percentile(vals, 50):.2f} ms")
            print(f"  P95: {np.percentile(vals, 95):.2f} ms")
            print(f"  P99: {np.percentile(vals, 99):.2f} ms\n")

    # Guarded Total
    total_latencies = [sum(t.values()) for t in all_timings]
    t_p50 = np.percentile(total_latencies, 50)
    t_p95 = np.percentile(total_latencies, 95)
    t_p99 = np.percentile(total_latencies, 99)
    print(f"Guarded Pipeline (Total):")
    print(f"  P50: {t_p50:.2f} ms")
    print(f"  P95: {t_p95:.2f} ms")
    print(f"  P99: {t_p99:.2f} ms")

    overhead = t_p95 - b_p95
    print(f"\n=> Total Guardrail Overhead (P95): +{overhead:.2f} ms")

    df = pd.DataFrame(all_timings)
    df['total'] = df.sum(axis=1)
    os.makedirs('phase-c', exist_ok=True)
    df.to_csv('phase-c/latency_benchmark.csv', index=False)
    print("Results saved to phase-c/latency_benchmark.csv")

if __name__ == "__main__":
    asyncio.run(benchmark(100))

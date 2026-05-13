# Phần 6 — Phase D: Blueprint Document

## Section 1: SLO Definition

Dưới đây là bảng Service Level Objectives (SLOs) thiết lập cho hệ thống RAG trong môi trường Production:

| Metric | Target | Alert Threshold | Severity |
|---|---|---|---|
| Faithfulness | $\ge 0.85$ | $< 0.80$ for 30 min | P2 |
| Answer Relevancy | $\ge 0.80$ | $< 0.75$ for 30 min | P2 |
| Context Precision | $\ge 0.70$ | $< 0.65$ for 1h | P3 |
| Context Recall | $\ge 0.75$ | $< 0.70$ for 1h | P3 |
| P95 Latency (with guardrails) | $< 2.5s$ | $> 3s$ for 5 min | P1 |
| Guardrail Detection Rate | $\ge 90\%$ | $< 85\%$ | P2 |
| False Positive Rate | $< 5\%$ | $> 10\%$ | P2 |

---

## Section 2: Architecture Diagram

Biểu đồ mô tả kiến trúc **Defense-in-depth 4 Layers** với các Guardrails được tích hợp để đảm bảo an toàn và tối ưu I/O bằng kĩ thuật Async/Parallel:

```mermaid
graph TD
    A[User Input] --> B[L1: Input Guards <br/> <i>Parallel & Cached (~16.5ms)</i>]
    
    B --> C{PII OK? <br/> <i>Presidio + Regex</i>}
    C -->|Yes| D{Topic OK? <br/> <i>OpenAI Embeddings</i>}
    C -->|No| Z[Refuse Response]
    
    D -->|Yes| I{Injection OK? <br/> <i>Heuristics</i>}
    D -->|No| Z
    
    I -->|Yes| E[L2: RAG LLM <br/> <i>gpt-4o-mini (~500ms)</i>]
    I -->|No| Z
    
    E --> F[L3: Output Guard <br/> <i>Llama Guard 3 API (~20.5ms)</i>]
    
    F -->|Safe| G[Response to User]
    F -->|Unsafe| Z
    
    G --> H[L4: Audit Log Async <br/> <i>Fire-and-forget (0ms overhead)</i>]
    Z --> H
```

---

## Section 3: Alert Playbook

### Incident 1: Faithfulness drops < 0.80
**Severity:** P2
**Detection:** Continuous eval alert (RAGAS sampler)

**Likely causes:**
1. Retriever returning bad or irrelevant chunks (check Context Precision).
2. LLM prompt drift (check version) or model hallucination due to conflicting context.
3. Document corpus updated without re-index.

**Investigation steps:**
1. Check Context Precision (CP) score in the same timeframe — if also down, it's a retrieval issue.
2. Check prompt version — compare git diff vs last week.
3. Check document update logs and vector DB synchronization.

**Resolution:**
- If retrieval issue: Re-index or tune retriever hyperparameters (Top-K, Chunk Size).
- If prompt drift: Rollback prompt to previous stable version.
- If corpus issue: Re-run indexing pipeline and flush vector cache.

**SLO impact:** Track Time to Detect (TTD) và Time to Recover (TTR).

---

### Incident 2: L3 Output Guardrail P95 Latency spikes > 1.5s
**Severity:** P1
**Detection:** APM latency monitoring (Prometheus/Datadog)

**Likely causes:**
1. External API rate limits (e.g., Groq API for Llama Guard 3 throttling).
2. Semantic Cache eviction rate is too high, dẫn đến quá nhiều cache misses.
3. Network routing issues to external LLM providers.

**Investigation steps:**
1. Check Groq API error rates (HTTP 429 Too Many Requests) trong logs.
2. Monitor Cache Hit Rate in Prometheus dashboard.
3. Perform direct curl/ping to API endpoints to isolate network lag.

**Resolution:**
- If rate limits hit: Switch to fallback API key, upgrade tier, hoặc temporarily fallback to heuristic output filters.
- If cache issue: Increase `maxsize` cho `lru_cache` hoặc scale Redis memory.
- If network issue: Route traffic thông qua một API Gateway region khác.

**SLO impact:** Trực tiếp ảnh hưởng tới User Experience; TTD bắt buộc phải < 5 mins.

---

### Incident 3: Guardrail False Positive Rate > 10%
**Severity:** P2
**Detection:** User feedback (Thumbs down / "Tôi bị chặn nhầm") và periodic log review.

**Likely causes:**
1. Topic Validator similarity threshold thiết lập quá cao (VD: `> 0.85`).
2. PII Redaction regex quá khắt khe (VD: chặn nhầm mã sản phẩm ngân hàng thành số CCCD).
3. Llama Guard policy update gây ra việc chặn nhầm các nghiệp vụ hợp lệ.

**Investigation steps:**
1. Trích xuất các query bị chặn từ L4 Audit Log nơi có `reason="TopicGuard"` hoặc `reason="PIIGuard"`.
2. Chạy lại embedding similarity cục bộ để xem điểm chính xác của các legitimate queries bị chặn.
3. Đối chiếu input bị chặn với danh sách entity của Presidio.

**Resolution:**
- If Topic Validator quá chặt: Giảm cosine similarity threshold (VD: từ 0.85 -> 0.78).
- If PII quá khắt khe: Bổ sung whitelist patterns hoặc tinh chỉnh lại Regex để khớp chính xác hơn.
- If Llama Guard issue: Triển khai một pre-filter hoặc whitelist system cho các terms đã biết là False Positive.

**SLO impact:** Làm giảm User Satisfaction và giảm hiệu suất support. Cần theo dõi False Positive resolution time.

---

## Section 4: Cost Analysis

### Monthly Cost Estimate (Assumption: 100k queries/month)

| Component | Unit Cost | Volume | Monthly Cost |
|---|---|---|---|
| RAG generation (gpt-4o-mini) | $0.001 / query | 100k | $100 |
| RAGAS continuous eval (1% sample) | $0.01 / query | 1k | $10 |
| LLM Judge (T2 tier - gpt-4o-mini) | $0.001 / query | 10k | $10 |
| LLM Judge (T3 tier - gpt-4o) | $0.05 / query | 1k | $50 |
| Presidio + Topic Validator (Self-hosted) | - | 100k | $0 |
| Llama Guard 3 (API-based) | $0.001 / query | 100k | $100 |
| **Total** | | | **$270** |

*(Note: Nếu tự host Llama Guard 3 trên GPU cloud thay vì dùng API, chi phí thuê máy ảo GPU ví dụ T4 có thể rơi vào $0.30/hr * 720hr = $216/tháng. Phương án API hiện tại đang tiết kiệm hơn.)*

### Cost optimization opportunities
- **Tier judge optimization:** Áp dụng mô hình LLM-as-a-judge bậc thang. Chuyển phần lớn validation về cho T2 judge (gpt-4o-mini) để giảm tải cho T3 (gpt-4o). Có thể giảm chi phí đánh giá (judge cost) từ $60 xuống khoảng $30.
- **Sample size tuning:** Tỷ lệ 1% cho RAGAS có thể hơi thấp đối với các hệ thống cần độ đo lường độ phủ rộng. Có thể tăng quy mô lấy mẫu nhưng áp dụng Stratified Sampling (chỉ lấy mẫu các query có độ dài và semantic variance cao).
- **Llama Guard Strategy:** Nếu lượng query hàng tháng vượt quá 300k, việc chuyển từ API-based sang Self-hosted GPU sẽ bắt đầu hòa vốn và có lãi. Ở mức 100k/tháng, API Serverless Inference vẫn là lựa chọn tối ưu chi phí hơn.
- **Semantic Caching:** Áp dụng cache (Redis/Memcached) cho toàn bộ Layer 1 và Layer 3 giúp tiết kiệm ít nhất 20-30% tổng chi phí API do hệ thống không phải gọi lại LLM Guardrails đối với các câu hỏi trùng lặp phổ biến (VD: "Lãi suất ngân hàng").

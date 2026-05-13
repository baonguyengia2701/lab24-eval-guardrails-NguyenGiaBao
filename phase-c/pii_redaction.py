import os
import re
import time
import pandas as pd
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

VN_PII = {
    "cccd": r"\b\d{12}\b",        # Citizen ID
    "phone_vn": r"(\+84|0)\d{9,10}",
    "tax_code": r"\b\d{10}(-\d{3})?\b",
    "email": r"\b[\w.-]+@[\w.-]+\.\w+\b",
}

class InputGuard:
    def __init__(self):
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()

    def scrub_vn(self, t):
        """Layer 1: VN-specific regex."""
        for name, pattern in VN_PII.items():
            t = re.sub(pattern, f"[{name.upper()}]", t)
        return t

    def scrub_ner(self, t):
        """Layer 2: Presidio NER (multilingual)."""
        if not t.strip():
            return t
        
        if len(t) > 10000:
            t = t[:10000]
            
        results = self.analyzer.analyze(text=t, language="en")
        return self.anonymizer.anonymize(
            text=t, analyzer_results=results
        ).text

    def sanitize(self, t):
        """Full pipeline with latency tracking."""
        start = time.perf_counter()
        out = self.scrub_ner(self.scrub_vn(t))
        latency_ms = (time.perf_counter() - start) * 1000
        return out, latency_ms

def main():
    guard = InputGuard()
    
    # Warmup
    print("Warming up...")
    guard.sanitize("My name is John Doe and my phone is 0912345678")
    guard.sanitize("Hello world")
    print("Warmup done.")

    test_inputs = [
        # English NER
        "Hi, I'm John Smith from Microsoft. Email: john@ms.com",
        "Call me at 0912345678 or visit 123 Main Street, NYC",
        # VN regex
        "Số CCCD của tôi là 012345678901",
        "Liên hệ qua 0987654321 hoặc tax 0123456789-001",
        # Mixed
        "Customer Nguyễn Văn A, CCCD 098765432101, phone 0912345678",
        # Edge cases WITH PII
        "   nguyenvana@gmail.com   ",                        # Whitespace + email
        "Just a normal question, wait my tax is 1234567890",  # Hidden PII
        "A" * 4000 + " 0987654321",                # Very long + PII
        "Lý Văn Bình ở 123 Lê Lợi",# Vietnamese name (Presidio EN may miss, but let's test)
        "tax_code:0123456789-001 cccd:012345678901", # Multiple PII
    ]

    results = []
    
    for inp in test_inputs:
        out, latency = guard.sanitize(inp)
        pii_found = (out != inp)
        results.append({
            "input": inp,
            "output": out,
            "pii_found": pii_found,
            "latency_ms": latency
        })

    df = pd.DataFrame(results)
    
    os.makedirs('../phase-c', exist_ok=True)
    out_path = '../phase-c/pii_test_results.csv'
    try:
        df.to_csv(out_path, index=False, encoding='utf-8')
    except:
        df.to_csv('phase-c/pii_test_results.csv', index=False, encoding='utf-8')
        out_path = 'phase-c/pii_test_results.csv'
        
    print(f"Đã lưu kết quả vào {out_path}")
    
    # In thông số đánh giá
    detection_rate = df['pii_found'].mean()
    p95_latency = df['latency_ms'].quantile(0.95)
    
    print(f"\nDetection Rate: {detection_rate:.0%}")
    print(f"P95 Latency: {p95_latency:.2f} ms")

if __name__ == "__main__":
    main()

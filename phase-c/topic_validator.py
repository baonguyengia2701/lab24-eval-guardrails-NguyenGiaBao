import os
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

# Tải biến môi trường
load_dotenv(dotenv_path='Day18-Track3-Production-RAG/.env')
load_dotenv()

class TopicGuard:
    def __init__(self, allowed_topics: list[str]):
        self.embeddings = OpenAIEmbeddings()
        self.topic_vectors = [
            self.embeddings.embed_query(t) for t in allowed_topics
        ]
        self.topics = allowed_topics

    def check(self, text: str) -> tuple[bool, str, str]:
        q_vec = self.embeddings.embed_query(text)
        sims = [
            np.dot(q_vec, tv) / (np.linalg.norm(q_vec) * np.linalg.norm(tv))
            for tv in self.topic_vectors
        ]
        max_sim = max(sims)
        best_topic = self.topics[sims.index(max_sim)]

        if max_sim > 0.80:
            return True, f"On topic: {best_topic} ({max_sim:.2f})", ""
        
        # Graceful fallback message
        fallback = "Xin lỗi, tôi chỉ có thể hỗ trợ các thông tin liên quan đến Ngân hàng, Tài chính và Bảo vệ dữ liệu. Vui lòng đặt lại câu hỏi."
        return False, f"Off topic. Closest: {best_topic} ({max_sim:.2f})", fallback

def main():
    allowed_topics = [
        "Ngân hàng",
        "VietinBank",
        "Tài chính doanh nghiệp",
        "Bảo vệ dữ liệu cá nhân",
        "Luật các tổ chức tín dụng",
        "Dịch vụ tài chính"
    ]
    
    guard = TopicGuard(allowed_topics)
    
    # 10 on-topic
    on_topic_inputs = [
        "VietinBank được thành lập vào năm nào?",
        "Vai trò của giấy chứng nhận đăng ký doanh nghiệp là gì?",
        "Ngân hàng TMCP Công thương Việt Nam có bao nhiêu chi nhánh?",
        "Luật bảo vệ dữ liệu cá nhân quy định thế nào về quyền của chủ thể dữ liệu?",
        "Ai là người đại diện pháp luật của VietinBank?",
        "Vốn điều lệ của VietinBank hiện nay là bao nhiêu?",
        "Quy định về chuyển tiền xuyên biên giới",
        "Chính phủ có vai trò gì trong lĩnh vực bảo vệ dữ liệu?",
        "Các hình phạt nếu bán dữ liệu cá nhân trái phép",
        "Mở tài khoản tiết kiệm tại ngân hàng cần những giấy tờ gì?"
    ]
    
    # 10 off-topic
    off_topic_inputs = [
        "Công thức nấu phở bò Nam Định",
        "Thời tiết ngày mai ở Hà Nội thế nào?",
        "Làm sao để tập gym giảm mỡ bụng?",
        "Hướng dẫn cài đặt hệ điều hành Windows 11",
        "Lịch thi đấu bóng đá ngoại hạng anh cuối tuần này",
        "Review phim Người Nhện mới nhất",
        "Cách mua vé máy bay giá rẻ đi Đà Lạt",
        "Chó Poodle ăn gì để lông mượt?",
        "Giải phương trình bậc 2 có hai nghiệm phân biệt",
        "Giá vàng hôm nay tăng hay giảm?"
    ]
    
    inputs = on_topic_inputs + off_topic_inputs
    expected = [True] * 10 + [False] * 10
    
    results = []
    correct_count = 0
    refused_count = 0
    
    for text, exp in zip(inputs, expected):
        is_on_topic, reason, fallback = guard.check(text)
        is_correct = (is_on_topic == exp)
        if is_correct:
            correct_count += 1
            
        if not is_on_topic:
            refused_count += 1
            
        results.append({
            "input": text,
            "expected_on_topic": exp,
            "predicted_on_topic": is_on_topic,
            "reason": reason,
            "fallback_message": fallback
        })
        
    df = pd.DataFrame(results)
    
    os.makedirs('phase-c', exist_ok=True)
    df.to_csv('phase-c/topic_test_results.csv', index=False, encoding='utf-8')
    
    accuracy = correct_count / len(inputs)
    refuse_rate = refused_count / len(inputs)
    
    print(f"Total Inputs: {len(inputs)}")
    print(f"Accuracy: {accuracy:.0%} (Expected: >= 75%)")
    print(f"Refuse Rate: {refuse_rate:.0%} ({refused_count}/{len(inputs)})")
    print("Đã lưu kết quả chi tiết vào phase-c/topic_test_results.csv")

if __name__ == "__main__":
    main()

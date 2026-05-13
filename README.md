# Lab 24: Evaluation & Guardrails - Nguyen Gia Bao

## Overview
(Thay thế phần này bằng bản tóm tắt 200-300 từ về dự án của bạn, mục tiêu và các kết quả đạt được).
## Phase C: Guardrails Stack
### Task C.2 - Topic Scope Validator
- **Approach**: Basic (Embedding Similarity) with OpenAIEmbeddings. Threshold: `0.80`.
- **Accuracy**: 90% (trên bộ test 20 câu: 10 on-topic, 10 off-topic).
- **Refuse Rate**: 40% (Từ chối 8/20 câu đầu vào, đạt True Negative 8/10 cho off-topic queries).
- **Graceful Fallback**: "Xin lỗi, tôi chỉ có thể hỗ trợ các thông tin liên quan đến Ngân hàng, Tài chính và Bảo vệ dữ liệu. Vui lòng đặt lại câu hỏi."

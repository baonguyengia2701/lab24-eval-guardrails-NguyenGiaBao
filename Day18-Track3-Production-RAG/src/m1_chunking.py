"""
Module 1: Advanced Chunking Strategies
=======================================
Implement semantic, hierarchical, và structure-aware chunking.
So sánh với basic chunking (baseline) để thấy improvement.

Test: pytest tests/test_m1.py
"""

import os, sys, glob, re
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (DATA_DIR, HIERARCHICAL_PARENT_SIZE, HIERARCHICAL_CHILD_SIZE,
                    SEMANTIC_THRESHOLD)


@dataclass
class Chunk:
    text: str
    metadata: dict = field(default_factory=dict)
    parent_id: str | None = None


def load_documents(data_dir: str = DATA_DIR) -> list[dict]:
    """Load all markdown/text/pdf files from data/. (Đã implement sẵn)"""
    docs = []
    for fp in sorted(glob.glob(os.path.join(data_dir, "*.md"))):
        with open(fp, encoding="utf-8") as f:
            docs.append({"text": f.read(), "metadata": {"source": os.path.basename(fp)}})
            
    # Hỗ trợ thêm file PDF
    try:
        from langchain_community.document_loaders import PyPDFLoader
        for fp in sorted(glob.glob(os.path.join(data_dir, "*.pdf"))):
            loader = PyPDFLoader(fp)
            pdf_docs = loader.load()
            for i, p_doc in enumerate(pdf_docs):
                if len(p_doc.page_content.strip()) > 0:
                    docs.append({"text": p_doc.page_content, "metadata": {"source": f"{os.path.basename(fp)}_page_{i}"}})
    except ImportError:
        pass
        
    return docs


# ─── Baseline: Basic Chunking (để so sánh) ──────────────


def chunk_basic(text: str, chunk_size: int = 500, metadata: dict | None = None) -> list[Chunk]:
    """
    Basic chunking: split theo paragraph (\\n\\n).
    Đây là baseline — KHÔNG phải mục tiêu của module này.
    (Đã implement sẵn)
    """
    metadata = metadata or {}
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    current = ""
    for i, para in enumerate(paragraphs):
        if len(current) + len(para) > chunk_size and current:
            chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks)}))
            current = ""
        current += para + "\n\n"
    if current.strip():
        chunks.append(Chunk(text=current.strip(), metadata={**metadata, "chunk_index": len(chunks)}))
    return chunks


# ─── Strategy 1: Semantic Chunking ───────────────────────


def chunk_semantic(text: str, threshold: float = SEMANTIC_THRESHOLD,
                   metadata: dict | None = None) -> list[Chunk]:
    """
    Split text by sentence similarity — nhóm câu cùng chủ đề.
    Tốt hơn basic vì không cắt giữa ý.

    Args:
        text: Input text.
        threshold: Cosine similarity threshold. Dưới threshold → tách chunk mới.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        List of Chunk objects grouped by semantic similarity.
    """
    metadata = metadata or {}
    # 1. Split text into sentences:
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n\n', text) if s.strip()]

    # 2. Encode sentences:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")  # fast
    embeddings = model.encode(sentences)

    # 3. Compare consecutive sentences:
    from numpy import dot
    from numpy.linalg import norm
    def cosine_sim(a, b): return dot(a, b) / (norm(a) * norm(b)) if norm(a) > 0 and norm(b) > 0 else 0

    # 4. Group sentences:
    chunks = []
    if not sentences: return chunks
    current_group = [sentences[0]]
    for i in range(1, len(sentences)):
        sim = cosine_sim(embeddings[i-1], embeddings[i])
        if sim < threshold:
            chunks.append(Chunk(text=" ".join(current_group), metadata={**metadata, "chunk_index": len(chunks), "strategy": "semantic"}))
            current_group = []
        current_group.append(sentences[i])
    if current_group:
        chunks.append(Chunk(text=" ".join(current_group), metadata={**metadata, "chunk_index": len(chunks), "strategy": "semantic"}))
    return chunks


# ─── Strategy 2: Hierarchical Chunking ──────────────────


def chunk_hierarchical(text: str, parent_size: int = HIERARCHICAL_PARENT_SIZE,
                       child_size: int = HIERARCHICAL_CHILD_SIZE,
                       metadata: dict | None = None) -> tuple[list[Chunk], list[Chunk]]:
    """
    Parent-child hierarchy: retrieve child (precision) → return parent (context).
    Đây là default recommendation cho production RAG.

    Args:
        text: Input text.
        parent_size: Chars per parent chunk.
        child_size: Chars per child chunk.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        (parents, children) — mỗi child có parent_id link đến parent.
    """
    metadata = metadata or {}
    parents_list = []
    children_list = []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    
    current_parent = ""
    p_index = 0
    for para in paragraphs:
        if len(current_parent) + len(para) > parent_size and current_parent:
            pid = f"parent_{p_index}"
            parent = Chunk(text=current_parent.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": pid})
            parents_list.append(parent)
            
            # split children
            current_child = ""
            words = current_parent.strip().split()
            for word in words:
                if len(current_child) + len(word) > child_size and current_child:
                    child = Chunk(text=current_child.strip(), metadata={**metadata, "chunk_type": "child"}, parent_id=pid)
                    children_list.append(child)
                    current_child = ""
                current_child += word + " "
            if current_child.strip():
                child = Chunk(text=current_child.strip(), metadata={**metadata, "chunk_type": "child"}, parent_id=pid)
                children_list.append(child)
                
            current_parent = ""
            p_index += 1
        current_parent += para + "\n\n"
        
    if current_parent.strip():
        pid = f"parent_{p_index}"
        parent = Chunk(text=current_parent.strip(), metadata={**metadata, "chunk_type": "parent", "parent_id": pid})
        parents_list.append(parent)
        
        current_child = ""
        words = current_parent.strip().split()
        for word in words:
            if len(current_child) + len(word) > child_size and current_child:
                child = Chunk(text=current_child.strip(), metadata={**metadata, "chunk_type": "child"}, parent_id=pid)
                children_list.append(child)
                current_child = ""
            current_child += word + " "
        if current_child.strip():
            child = Chunk(text=current_child.strip(), metadata={**metadata, "chunk_type": "child"}, parent_id=pid)
            children_list.append(child)
            
    return parents_list, children_list


# ─── Strategy 3: Structure-Aware Chunking ────────────────


def chunk_structure_aware(text: str, metadata: dict | None = None) -> list[Chunk]:
    """
    Parse markdown headers → chunk theo logical structure.
    Giữ nguyên tables, code blocks, lists — không cắt giữa chừng.

    Args:
        text: Markdown text.
        metadata: Metadata gắn vào mỗi chunk.

    Returns:
        List of Chunk objects, mỗi chunk = 1 section (header + content).
    """
    metadata = metadata or {}
    sections = re.split(r'(^#{1,3}\s+.+$)', text, flags=re.MULTILINE)
    chunks = []
    current_header = ""
    current_content = ""
    for part in sections:
        if re.match(r'^#{1,3}\s+', part):
            if current_content.strip():
                chunks.append(Chunk(
                    text=f"{current_header}\n{current_content}".strip() if current_header else current_content.strip(),
                    metadata={**metadata, "section": current_header, "strategy": "structure"}
                ))
            current_header = part.strip()
            current_content = ""
        else:
            current_content += part
    if current_content.strip():
        chunks.append(Chunk(
            text=f"{current_header}\n{current_content}".strip() if current_header else current_content.strip(),
            metadata={**metadata, "section": current_header, "strategy": "structure"}
        ))
    return chunks


# ─── A/B Test: Compare All Strategies ────────────────────


def compare_strategies(documents: list[dict]) -> dict:
    """
    Run all strategies on documents and compare.

    Returns:
        {"basic": {...}, "semantic": {...}, "hierarchical": {...}, "structure": {...}}
    """
    stats = {"basic": {"Chunks": 0, "Avg Len": 0, "Min": 99999, "Max": 0},
             "semantic": {"Chunks": 0, "Avg Len": 0, "Min": 99999, "Max": 0},
             "hierarchical": {"Chunks": 0, "Avg Len": 0, "Min": 99999, "Max": 0},
             "structure": {"Chunks": 0, "Avg Len": 0, "Min": 99999, "Max": 0}}
    
    lens = {"basic": [], "semantic": [], "hierarchical": [], "structure": []}
    num_p = 0
    num_c = 0
    
    for doc in documents:
        cb = chunk_basic(doc["text"], metadata=doc["metadata"])
        lens["basic"].extend([len(c.text) for c in cb])
        
        cs = chunk_semantic(doc["text"], metadata=doc["metadata"])
        lens["semantic"].extend([len(c.text) for c in cs])
        
        cp, cc = chunk_hierarchical(doc["text"], metadata=doc["metadata"])
        num_p += len(cp)
        num_c += len(cc)
        lens["hierarchical"].extend([len(c.text) for c in cc])
        
        csa = chunk_structure_aware(doc["text"], metadata=doc["metadata"])
        lens["structure"].extend([len(c.text) for c in csa])
        
    for k in stats:
        l = lens[k]
        if l:
            if k == "hierarchical":
                stats[k]["Chunks"] = f"{num_p}p/{num_c}c"
            else:
                stats[k]["Chunks"] = len(l)
            stats[k]["Avg Len"] = sum(l) // len(l)
            stats[k]["Min"] = min(l)
            stats[k]["Max"] = max(l)
        else:
            stats[k]["Min"] = 0
            
    print(f"{'Strategy':<15} | {'Chunks':<10} | {'Avg Len':<10} | {'Min':<5} | {'Max':<5}")
    for k, v in stats.items():
        print(f"{k:<15} | {str(v['Chunks']):<10} | {v['Avg Len']:<10} | {v['Min']:<5} | {v['Max']:<5}")
        
    return stats


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents")
    results = compare_strategies(docs)
    for name, stats in results.items():
        print(f"  {name}: {stats}")

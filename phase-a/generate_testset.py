import os
from dotenv import load_dotenv
from ragas.testset import TestsetGenerator
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.testset.synthesizers.single_hop.specific import SingleHopSpecificQuerySynthesizer
from ragas.testset.synthesizers.multi_hop.specific import MultiHopSpecificQuerySynthesizer
from ragas.testset.synthesizers.multi_hop.abstract import MultiHopAbstractQuerySynthesizer
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas.run_config import RunConfig

# Load environment variables
load_dotenv()

def generate_test_set():
    # 1. Load documents from Day18 data folder
    data_path = "./Day18-Track3-Production-RAG/data"
    print(f"Loading documents from {data_path}...")
    
    loader = DirectoryLoader(data_path, glob="**/*.pdf", loader_cls=PyPDFLoader)
    documents = loader.load()
    
    if not documents:
        print("No documents found! Please check the data path.")
        return

    print(f"Loaded {len(documents)} document chunks.")

    # 2. Setup generator (Cập nhật cho Ragas v0.4.3)
    print("Initializing Ragas TestsetGenerator (v0.4.3)...")
    
    llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini", max_retries=5))
    embeddings = LangchainEmbeddingsWrapper(OpenAIEmbeddings(max_retries=5))

    generator = TestsetGenerator(
        llm=llm,
        embedding_model=embeddings
    )

    # 3. Define query distribution for 0.4.3
    # simple -> SingleHopSpecific
    # multi_context -> MultiHopSpecific
    # reasoning -> MultiHopAbstract
    query_distribution = [
        (SingleHopSpecificQuerySynthesizer(llm=llm), 0.5),
        (MultiHopSpecificQuerySynthesizer(llm=llm), 0.25),
        (MultiHopAbstractQuerySynthesizer(llm=llm), 0.25)
    ]

    # 4. Custom transforms to bypass HeadlineSplitter errors
    from ragas.testset.transforms.extractors import SummaryExtractor, EmbeddingExtractor
    from ragas.testset.transforms.extractors.llm_based import NERExtractor, ThemesExtractor
    from ragas.testset.transforms.filters import CustomNodeFilter
    from ragas.testset.transforms.relationship_builders import CosineSimilarityBuilder, OverlapScoreBuilder
    from ragas.testset.transforms.engine import Parallel
    from ragas.testset.graph import NodeType

    def filter_docs(node):
        return node.type == NodeType.DOCUMENT

    custom_transforms = [
        SummaryExtractor(llm=llm, filter_nodes=filter_docs),
        CustomNodeFilter(llm=llm, filter_nodes=filter_docs),
        Parallel(
            EmbeddingExtractor(
                embedding_model=embeddings,
                property_name="summary_embedding",
                embed_property_name="summary",
                filter_nodes=filter_docs,
            ),
            ThemesExtractor(llm=llm, filter_nodes=filter_docs),
            NERExtractor(llm=llm, filter_nodes=filter_docs)
        ),
        Parallel(
            CosineSimilarityBuilder(
                property_name="summary_embedding",
                new_property_name="summary_similarity",
                threshold=0.5,
                filter_nodes=filter_docs,
            ),
            OverlapScoreBuilder(threshold=0.01, filter_nodes=filter_docs)
        ),
    ]

    # 5. Generate test set
    print("Generating synthetic test set (this may take a few minutes)...")
    
    # Giới hạn max_workers=2 để tránh lỗi Connection error / RateLimitError
    run_config = RunConfig(max_workers=2, max_retries=10, timeout=120)
    
    testset = generator.generate_with_langchain_docs(
        documents=documents,
        testset_size=50,
        query_distribution=query_distribution,
        transforms=custom_transforms,
        run_config=run_config
    )

    # 6. Save results
    output_path = "./phase-a/testset_v1.csv"
    df = testset.to_pandas()
    
    # Map lại tên cột để khớp với yêu cầu của Lab
    column_mapping = {
        "user_input": "question",
        "reference": "ground_truth",
        "synthesizer_name": "evolution_type"
    }
    df = df.rename(columns=column_mapping)
    
    # Đảm bảo các cột cần thiết tồn tại
    required_cols = ["question", "ground_truth", "contexts", "evolution_type"]
    for col in required_cols:
        if col not in df.columns:
            df[col] = ""
            
    df = df[required_cols]
    
    df.to_csv(output_path, index=False)
    print(f"Test set saved to {output_path}")

    # 6. Verify distribution
    print("\nTest set distribution:")
    if 'evolution_type' in df.columns:
        print(df['evolution_type'].value_counts())
    else:
        print("Columns found:", df.columns.tolist())

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("CRITICAL: OPENAI_API_KEY not found. Please check your .env file.")
    else:
        generate_test_set()

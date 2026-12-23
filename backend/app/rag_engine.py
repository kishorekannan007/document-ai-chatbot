import os
from dotenv import load_dotenv
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
from llama_index.llms.groq import Groq
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing. Add it to backend/.env")

llm = Groq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), api_key=API_KEY)
embed_model = HuggingFaceEmbedding(
    model_name=os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
)

def create_document_index(file_path: str):
    documents = SimpleDirectoryReader(input_files=[file_path]).load_data()
    if not documents:
        raise ValueError("No readable text was found in this document.")
    return VectorStoreIndex.from_documents(documents, embed_model=embed_model)

def get_document_response(index, question: str):
    query_engine = index.as_query_engine(
        llm=llm,
        similarity_top_k=3,
        response_mode="compact",
    )
    return query_engine.query(question)

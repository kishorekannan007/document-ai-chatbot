import logging
import os
from functools import lru_cache

from dotenv import load_dotenv
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.response_synthesizers import get_response_synthesizer

load_dotenv()

logger = logging.getLogger(__name__)


class ConfigurationError(RuntimeError):
    pass


class DocumentProcessingError(RuntimeError):
    pass


class EmbeddingProviderError(RuntimeError):
    pass


class LLMProviderError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _get_embedding_model():
    api_key = os.getenv("EMBEDDING_API_KEY")
    if not api_key:
        raise ConfigurationError("EMBEDDING_API_KEY is not configured.")

    from llama_index.embeddings.google_genai import GoogleGenAIEmbedding

    return GoogleGenAIEmbedding(
        model_name=os.getenv("EMBEDDING_MODEL", "gemini-embedding-2-preview"),
        api_key=api_key,
    )


@lru_cache(maxsize=1)
def _get_llm():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ConfigurationError("GROQ_API_KEY is not configured.")

    from llama_index.llms.groq import Groq

    return Groq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        api_key=api_key,
    )


def create_document_index(file_path: str):
    try:
        documents = SimpleDirectoryReader(input_files=[file_path]).load_data()
    except Exception as exc:
        logger.exception("Document parsing failed.")
        raise DocumentProcessingError("The uploaded document could not be read.") from exc

    if not documents or not any(document.text.strip() for document in documents):
        raise DocumentProcessingError("No readable text was found in this document.")

    try:
        return VectorStoreIndex.from_documents(
            documents,
            embed_model=_get_embedding_model(),
        )
    except ConfigurationError:
        raise
    except Exception as exc:
        logger.exception("Hosted embedding provider failed while indexing a document.")
        raise EmbeddingProviderError(
            "The hosted embedding provider failed while indexing the document."
        ) from exc


def get_document_response(index, question: str):
    try:
        nodes = index.as_retriever(similarity_top_k=3).retrieve(question)
    except ConfigurationError:
        raise
    except Exception as exc:
        logger.exception("Hosted embedding provider failed while retrieving document context.")
        raise EmbeddingProviderError(
            "The hosted embedding provider failed while searching the document."
        ) from exc

    try:
        synthesizer = get_response_synthesizer(
            llm=_get_llm(),
            response_mode="compact",
        )
        return synthesizer.synthesize(query=question, nodes=nodes)
    except ConfigurationError:
        raise
    except Exception as exc:
        logger.exception("Groq failed while generating a document answer.")
        raise LLMProviderError("Groq failed while generating the answer.") from exc

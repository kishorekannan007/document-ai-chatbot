
import logging
import os
import time
import random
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

# Retry temporary API failures
def retry_api_call(operation, max_attempts=3):
    for attempt in range(max_attempts):
        try:
            return operation()

        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status is None:
                status = getattr(exc, "code", None)

            # Do not retry permanent client errors
            if status in (400, 401, 403, 404, 413, 422):
                raise

            if attempt == max_attempts - 1:
                logger.exception("API operation failed after retries.")
                raise

            delay = (2 ** attempt) + random.uniform(0, 0.5)

            logger.warning(
                "API request failed. Retry %s/%s in %.2f seconds. Error: %s",
                attempt + 1,
                max_attempts,
                delay,
                exc,
            )

            time.sleep(delay)

@lru_cache(maxsize=1)
def _get_embedding_model():
    api_key = os.getenv("EMBEDDING_API_KEY")

    if not api_key:
        raise ConfigurationError(
            "EMBEDDING_API_KEY is not configured."
        )

    from llama_index.embeddings.google_genai import GoogleGenAIEmbedding

    return GoogleGenAIEmbedding(
        model_name=os.getenv(
            "EMBEDDING_MODEL",
            "gemini-embedding-2-preview"
        ),
        api_key=api_key,
    )

@lru_cache(maxsize=1)
def _get_llm():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ConfigurationError(
            "GROQ_API_KEY is not configured."
        )

    from llama_index.llms.groq import Groq

    return Groq(
        model=os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        ),
        api_key=api_key,
    )

def create_document_index(file_path: str):

    try:
        documents = SimpleDirectoryReader(
            input_files=[file_path]
        ).load_data()

    except Exception as exc:
        logger.exception("Document parsing failed.")

        raise DocumentProcessingError(
            "The uploaded document could not be read."
        ) from exc

    if not documents or not any(
        document.text.strip() for document in documents
    ):
        raise DocumentProcessingError(
            "No readable text was found in this document."
        )

    try:
        embedding_model = _get_embedding_model()

        index = retry_api_call(
            lambda: VectorStoreIndex.from_documents(
                documents,
                embed_model=embedding_model,
            )
        )

        logger.info("Document indexed successfully.")

        return index

    except ConfigurationError:
        raise

    except Exception as exc:
        logger.exception("Gemini embedding failed.")

        raise EmbeddingProviderError(
            "Gemini embedding service failed after multiple attempts. "
            "Please try again."
        ) from exc

def get_document_response(index, question: str):

    try:
        nodes = retry_api_call(
            lambda: index.as_retriever(
                similarity_top_k=3
            ).retrieve(question)
        )

    except ConfigurationError:
        raise

    except Exception as exc:
        logger.exception("Document retrieval failed.")

        raise EmbeddingProviderError(
            "Gemini embedding service failed during document search."
        ) from exc

    try:
        synthesizer = get_response_synthesizer(
            llm=_get_llm(),
            response_mode="compact",
        )

        response = retry_api_call(
            lambda: synthesizer.synthesize(
                query=question,
                nodes=nodes,
            )
        )

        return response

    except ConfigurationError:
        raise

    except Exception as exc:
        logger.exception("Groq answer generation failed.")

        raise LLMProviderError(
            "Groq failed while generating the answer."
        ) from exc
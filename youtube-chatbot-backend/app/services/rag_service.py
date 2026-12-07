
import os
import logging
from functools import lru_cache

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_groq import ChatGroq

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import (
    RunnableParallel,
    RunnablePassthrough,
    RunnableLambda
)
from langchain_core.output_parsers import StrOutputParser

from app.services.translation import translate_to_english_docs
from app.services.transcription import fetch_transcript


logger = logging.getLogger(__name__)


# Initialize embedding model once
@lru_cache(maxsize=1)
def get_embeddings():

    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )


# Initialize Groq client once
@lru_cache(maxsize=1)
def get_llm():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing")

    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=api_key,
        timeout=60,
        max_retries=2
    )


# Cache FAISS indexes by video ID
video_cache = {}


def build_vector_store(video_id: str):

    logger.info("Building FAISS index for video: %s", video_id)

    transcript = fetch_transcript(video_id)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.create_documents([transcript])

    translated_chunks = translate_to_english_docs(chunks)

    if not translated_chunks:
        raise ValueError("No document chunks available")

    vector_store = FAISS.from_documents(
        translated_chunks,
        embedding=get_embeddings()
    )

    logger.info("FAISS index created for video: %s", video_id)

    return vector_store


def get_vector_store(video_id: str):

    if video_id not in video_cache:
        video_cache[video_id] = build_vector_store(video_id)

    else:
        logger.info("Using cached FAISS index for video: %s", video_id)

    return video_cache[video_id]


def rag_services(video_id: str, question: str):

    vector_store = get_vector_store(video_id)

    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 3}
    )

    prompt = PromptTemplate(
        template="""You are a helpful assistant.

Answer the question using only the provided context.
If the answer is not available in the context,
clearly say that you cannot find it.

Context:
{context}

Question:
{question}

Answer:""",
        input_variables=["context", "question"]
    )

    def format_docs(docs):

        return "\n\n".join(
            doc.page_content for doc in docs
        )

    parallel_chain = RunnableParallel({
        "context": retriever | RunnableLambda(format_docs),
        "question": RunnablePassthrough()
    })

    main_chain = (
        parallel_chain
        | prompt
        | get_llm()
        | StrOutputParser()
    )

    answer = main_chain.invoke(question)

    return {"answere": answer}


import os
from functools import lru_cache

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.output_parsers import StrOutputParser


# Initialize Groq only once
@lru_cache(maxsize=1)
def get_groq_llm():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing")

    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=api_key,
        timeout=60,
        max_retries=2
    )


# Cache translated transcripts
@lru_cache(maxsize=32)
def translate_to_english(text: str) -> str:

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=3000,
        chunk_overlap=200
    )

    chunks = splitter.split_text(text)

    prompt = PromptTemplate(
        template="""Translate the following text to English.
Return only the translated text.

Text:
{text}

Translation:""",
        input_variables=["text"]
    )

    chain = prompt | get_groq_llm() | StrOutputParser()

    translated = []

    for chunk in chunks:
        result = chain.invoke({"text": chunk})
        translated.append(result)

    return "\n".join(translated)


# Cache fetched and translated transcripts by video ID
@lru_cache(maxsize=32)
def fetch_transcript(video_id: str) -> str:

    api = YouTubeTranscriptApi()

    try:

        transcript_list = api.fetch(
            video_id,
            languages=["en"]
        )

        return " ".join(
            chunk.text for chunk in transcript_list
        )

    except NoTranscriptFound:

        available = list(api.list(video_id))

        if not available:
            raise ValueError(
                f"No transcript available for video: {video_id}"
            )

        first = available[0]

        transcript_list = api.fetch(
            video_id,
            languages=[first.language_code]
        )

        transcript = " ".join(
            chunk.text for chunk in transcript_list
        )

        return translate_to_english(transcript)

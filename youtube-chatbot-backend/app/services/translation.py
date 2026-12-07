import os
from langdetect import detect
from langchain_core.documents import Document
from langchain_groq import ChatGroq
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"))





def translate_to_english_docs(docs: list[Document]) -> list[Document]:
    translated_docs = []

    for doc in docs:
        text = doc.page_content

        # detect language safely
        try:
            lang = detect(text)
        except:
            lang = "unknown"

        # if already English → keep as is
        if lang == "en":
            translated_text = text
        else:
            try:
                prompt = f"""You are a translation system.
Translate the following text into clear English.
Do NOT add explanations.

Text:
{text}
"""
                translated_text = llm.invoke(prompt).content
            except Exception as e:
                print(f"Translation failed, using original text. Error: {e}")
                translated_text = text

        # preserve metadata (VERY important for RAG)
        translated_docs.append(
            Document(
                page_content=translated_text,
                metadata=doc.metadata
            )
        )

    return translated_docs
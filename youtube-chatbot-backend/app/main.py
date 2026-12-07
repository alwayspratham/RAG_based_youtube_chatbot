from dotenv import load_dotenv
from pathlib import Path

# Load .env from the project root regardless of where uvicorn is launched from
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI
from app.schemas.request import Request
from app.schemas.response import Response
from app.services.rag_service import rag_services
from app.services.youtube_service import get_video_id
app=FastAPI()

@app.get("/")
def server():
    return {"message":"Server chalo hogaya hai boss"}

@app.post("/get_id",response_model=Response)
async def get_id(req:Request):
    ide=req.video_id
    question=req.question
    video_id=get_video_id(ide)
    print(f"{type(video_id)}:{video_id}")
    print(f"{type(question)}:{question}")

    res=rag_services(video_id=video_id,question=question)
    return res
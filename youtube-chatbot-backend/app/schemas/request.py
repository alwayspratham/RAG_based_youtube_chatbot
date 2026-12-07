from pydantic import BaseModel

class Request(BaseModel):
    video_id:str
    question:str

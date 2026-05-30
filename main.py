from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from schemas import ArthaIQAPIResponse
from engine import process_artha_iq_cycle
from pydantic import BaseModel

app = FastAPI(title="ArthaIQ AI Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "ajoygames.com"
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserInput(BaseModel):
    text: str

@app.get("/")
async def serve_frontend():
    return FileResponse("index.html")

@app.post("/api/audit", response_model=ArthaIQAPIResponse)
async def audit_transaction(payload: UserInput):
    try:
        result = process_artha_iq_cycle(payload.text)
        return result
    except Exception as e:
        print(f"Server Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal AI Engine Failure")

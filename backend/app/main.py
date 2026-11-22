from fastapi import FastAPI
from pydantic import BaseModel


app = FastAPI(
    title="Rahat Öyrən API",
    description="Teacher-led education support API.",
    version="0.1.0",
)


class HealthResponse(BaseModel):
    status: str
    service: str


@app.get("/")
def root():
    return {
        "service": "rahat-oyren-api",
        "version": "0.1.0",
    }


@app.get("/api/v1/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        service="rahat-oyren-api",
    )

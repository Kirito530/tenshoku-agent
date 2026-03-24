from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ai import router as ai_router
from app.api.dedup import router as dedup_router
from app.api.diagnosis import router as diagnosis_router
from app.api.discovery import router as discovery_router
from app.api.jobs import router as jobs_router
from app.api.preferences import router as preferences_router
from app.api.url_eval import router as url_eval_router
from app.db.session import create_db_and_tables
import app.models  # noqa: F401

app = FastAPI(title="Job Agent MVP API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


app.include_router(ai_router)
app.include_router(dedup_router)
app.include_router(diagnosis_router)
app.include_router(discovery_router)
app.include_router(preferences_router)
app.include_router(jobs_router)
app.include_router(url_eval_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}

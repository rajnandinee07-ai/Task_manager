
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.tasks import router as tasks_router
from backend.app.api.sections import router as sections_router


app = FastAPI(
    title="TaskMind API",
    description="Personal task management API",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


app.include_router(tasks_router)
app.include_router(sections_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth_router, parcels_router, organizations_router, warehouse_clients_router, event_submissions_router, ingest_router

app = FastAPI(
    title=settings.app_name,
    description="Fictional logistics coordination API used for a technical assessment.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(organizations_router)
app.include_router(parcels_router)
app.include_router(warehouse_clients_router)
app.include_router(event_submissions_router)
app.include_router(ingest_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

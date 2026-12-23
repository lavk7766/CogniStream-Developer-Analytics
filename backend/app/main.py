
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.health import router as health_router
from app.routes.analytics import router as analytics_router

app = FastAPI(
    title="CogniStream API",
    description="Developer Activity Analytics API",
    version="1.0.0"
)

# Allow the local React frontend to access FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(analytics_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to CogniStream API",
        "docs": "/docs"
    }

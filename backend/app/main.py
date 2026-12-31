from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.health import router as health_router
from app.routes.analytics import router as analytics_router

fastapi_app = FastAPI(
    title="CogniStream API",
    description="Developer Activity Analytics API",
    version="1.0.0"
)

fastapi_app.include_router(health_router)
fastapi_app.include_router(analytics_router)


@fastapi_app.get("/")
def root():
    return {
        "message": "Welcome to CogniStream API",
        "docs": "/docs"
    }


# Wrap the complete application so CORS headers are also applied
# to unhandled server-error responses.
app = CORSMiddleware(
    app=fastapi_app,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

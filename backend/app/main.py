from fastapi import FastAPI

from app.api.routes.repositories import router as repository_router
from app.api.routes.chat import router as chat_router
from fastapi.middleware.cors import CORSMiddleware



app = FastAPI(
    title="DevTrace",
    description="AI-powered codebase intelligence",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "https://devtrace-ebon.vercel.app",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Register API routers
app.include_router(
    repository_router,
    prefix="/api/v1",
)

app.include_router(
    chat_router,
    prefix="/api/v1",
)


@app.get("/")
def root():
    return {
        "app": "DevTrace",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
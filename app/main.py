from fastapi import FastAPI

app = FastAPI(title="Campus RAG API", version="0.1.0")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "campus-rag", "version": "0.1.0"}

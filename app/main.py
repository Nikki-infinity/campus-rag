import json
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import documents, rag

# 一行配置，之后所有 logger 都按这个格式输出
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("campus_rag")

app = FastAPI(title="Campus RAG API", version="0.1.0")


class ChatRequest(BaseModel):
    """请求体：Pydantic 会自动校验字段，不合法直接返回 422。"""

    question: str = Field(..., min_length=1, max_length=500, description="用户的问题")
    top_k: int = Field(5, ge=1, le=10, description="检索几块资料")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "campus-rag", "version": "0.1.0"}


@app.get("/api/documents")
def get_documents() -> dict:
    """已入库文档列表（从 chunks.jsonl 汇总，暂无上传/删除）。"""
    items = documents.list_documents()
    return {"count": len(items), "items": items}


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict:
    logger.info("收到问题: %s (top_k=%s)", req.question, req.top_k)
    try:
        result = rag.answer(req.question, req.top_k)
    except Exception:
        # 内部细节进日志（给开发者），对外只说人话（给用户）
        logger.exception("RAG 处理失败")
        raise HTTPException(status_code=503, detail="服务暂时不可用，请稍后再试")

    logger.info(
        "回答完成: refused=%s top_score=%s sources=%s",
        result["refused"], result["top_score"], len(result["sources"]),
    )
    return result


@app.post("/api/chat/stream")
def chat_stream(req: ChatRequest):
    """SSE 流式接口：逐条推送事件，前端边收边渲染。

    事件格式（每条一行 data: + 空行结尾）：
        data: {"type": "sources", "sources": [...], "top_score": 0.737}
        data: {"type": "delta", "text": "学生"}
        data: {"type": "done"}
    """
    logger.info("[stream] 收到问题: %s (top_k=%s)", req.question, req.top_k)

    def event_generator():
        try:
            for event in rag.answer_stream(req.question, req.top_k):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception:
            logger.exception("[stream] 流式回答失败")
            yield 'data: {"type": "error", "message": "服务暂时不可用"}\n\n'

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 让 nginx 别缓冲，否则流式会攒成一坨
        },
    )


# H5 前端（构建产物在 app/web）：根路径直接给聊天页面。
# 注意：mount 必须放在最后，这样 /docs、/api/* 先被匹配，剩下的才交给静态文件。
WEB_DIR = Path(__file__).resolve().parent / "web"
if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")

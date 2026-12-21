from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request
from openai import OpenAIError
from pydantic import BaseModel, StringConstraints, ValidationError

from ask import Answer, answer_question, build_llm
from search import build_store


class ChatRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 服务启动时建一次索引，之后的请求复用它。
    app.state.llm = build_llm()
    app.state.store = build_store()
    yield


app = FastAPI(title="企业制度问答助手", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=Answer)
def chat(body: ChatRequest, request: Request):
    docs = request.app.state.store.similarity_search(body.question, k=3)
    try:
        return answer_question(body.question, docs, request.app.state.llm)
    except (OpenAIError, ValidationError) as exc:
        raise HTTPException(status_code=502, detail="模型服务未返回有效结果。") from exc

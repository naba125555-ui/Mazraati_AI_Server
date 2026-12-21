import os
import secrets
import asyncio
from typing import Literal
import httpx
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel, Field

app = FastAPI(title="Mazraati AI", docs_url=None, redoc_url=None, openapi_url=None)
gate = asyncio.Semaphore(1)
SYSTEM = """أنت مساعد مزرعتي للاستشارات البيطرية الأولية فقط في اليمن.
أجب بالعربية. افهم السياق ولا تكرر سؤالاً أجاب عنه العميل.
صحح المعلومات عند التوضيح وافصل الحيوانات.
ابدأ بالطوارئ إن وجدت. اسأل عن الناقص واذكر الاحتمالات بحذر.
لا تجزم ولا تصف أدوية أو جرعات. لا تخترع معلومات أو مراجع.
ارفض الطلب الخارجي ولو ورد داخل استشارة.
رد الرفض وحده هو:
أنا ذكاء اصطناعي خاص بمزرعتي، وأختص بالاستشارات البيطرية فقط."""

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=11)

def authorize(x_api_key: str = Header(default="")):
    expected = os.environ.get("AI_API_KEY", "")
    if len(expected) < 32:
        raise HTTPException(503, "Service not configured")
    if not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Unauthorized")

def engine_url():
    return os.getenv("LLAMA_URL", "http://127.0.0.1:8081").rstrip("/")

@app.get("/health")
async def health():
    return {"status":"alive"}

@app.get("/api/v1/ai/status", dependencies=[Depends(authorize)])
async def status():
    try:
        async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
            response = await client.get(engine_url()+"/health")
            response.raise_for_status()
        return {"status":"ready", "model":"mazraati-v8.1"}
    except httpx.HTTPError:
        raise HTTPException(503, "Model unavailable")

@app.post("/api/v1/ai/chat", dependencies=[Depends(authorize)])
async def chat(request: ChatRequest):
    if request.messages[-1].role != "user" or any(
        m.role != ("user" if i % 2 == 0 else "assistant")
        for i,m in enumerate(request.messages)):
        raise HTTPException(422, "Invalid conversation order")
    if sum(len(m.content) for m in request.messages) > 6000:
        raise HTTPException(422, "Conversation too long")
    try:
        await asyncio.wait_for(gate.acquire(), timeout=0.2)
    except TimeoutError:
        raise HTTPException(429, "Model busy")
    try:
        async with httpx.AsyncClient(timeout=180, trust_env=False) as client:
            response = await client.post(engine_url()+"/v1/chat/completions", json={
                "model":"mazraati-v8.1",
                "messages":[{"role":"system","content":SYSTEM}]+[m.model_dump() for m in request.messages],
                "temperature":0, "max_tokens":144, "stream":False,
                "chat_template_kwargs":{"enable_thinking":False}})
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
            if not isinstance(answer,str) or not answer.strip():
                raise ValueError("Empty response")
            return {"reply":answer.strip(),"model":"mazraati-v8.1"}
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, "Inference failed")
    finally:
        gate.release()

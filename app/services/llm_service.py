"""Optional provider switch; mock mode needs no network or API key."""
from ..config import settings
import httpx

def answer_admission(question: str, chunks: list[tuple[str, str]]) -> str:
    if not chunks:
        return "I couldn't find that detail in the Northstar Institute guide. Please contact admissions@northstar.example for help."
    context="\n\n".join(f"Source: {name}\n{text}" for name,text in chunks)
    if settings.llm_provider.lower()=="openai" and settings.openai_api_key:
        try:
            response=httpx.post("https://api.openai.com/v1/chat/completions",headers={"Authorization":f"Bearer {settings.openai_api_key}"},json={"model":"gpt-4o-mini","messages":[{"role":"system","content":"Answer using only the supplied Northstar Institute excerpts. If they do not answer the question, say so."},{"role":"user","content":f"Question: {question}\n\nExcerpts:\n{context}"}],"temperature":0.2},timeout=20)
            response.raise_for_status(); return response.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError):
            pass
    if settings.llm_provider.lower()=="anthropic" and settings.anthropic_api_key:
        try:
            response=httpx.post("https://api.anthropic.com/v1/messages",headers={"x-api-key":settings.anthropic_api_key,"anthropic-version":"2023-06-01","content-type":"application/json"},json={"model":"claude-3-5-haiku-latest","max_tokens":500,"system":"Answer using only the supplied Northstar Institute excerpts. If they do not answer the question, say so.","messages":[{"role":"user","content":f"Question: {question}\n\nExcerpts:\n{context}"}]},timeout=20)
            response.raise_for_status(); return "".join(part.get("text","") for part in response.json().get("content",[]))
        except (httpx.HTTPError, KeyError, ValueError):
            pass
    return "Here is what the Northstar Institute guide says:\n\n" + "\n\n".join(text for _, text in chunks)

def enrich(text: str) -> str:
    """Generate optional learning-plan guidance when a provider key exists."""
    provider=settings.llm_provider.lower()
    try:
        if provider=="openai" and settings.openai_api_key:
            response=httpx.post("https://api.openai.com/v1/chat/completions",headers={"Authorization":f"Bearer {settings.openai_api_key}"},json={"model":"gpt-4o-mini","messages":[{"role":"user","content":text}],"temperature":0.3},timeout=20)
            response.raise_for_status(); return response.json()["choices"][0]["message"]["content"]
        if provider=="anthropic" and settings.anthropic_api_key:
            response=httpx.post("https://api.anthropic.com/v1/messages",headers={"x-api-key":settings.anthropic_api_key,"anthropic-version":"2023-06-01","content-type":"application/json"},json={"model":"claude-3-5-haiku-latest","max_tokens":400,"messages":[{"role":"user","content":text}]},timeout=20)
            response.raise_for_status(); return "".join(part.get("text","") for part in response.json().get("content",[]))
    except (httpx.HTTPError, KeyError, ValueError):
        return ""
    return ""

def assess_interview(question: str, answer: str, role: str) -> dict | None:
    """Return an optional rubric-based structured interview assessment."""
    prompt=("Assess this interview answer for relevance, depth, clarity, and keyword coverage. "
            "Return only JSON with keys score (0-10), dimensions (object with those four 0-10 scores), "
            "strengths (list), improvements (list), and model_outline (list). "
            f"Role: {role}\nQuestion: {question}\nAnswer: {answer}")
    result=enrich(prompt)
    if not result:
        return None
    import json
    try:
        value=json.loads(result[result.find("{"):result.rfind("}")+1])
        if all(key in value for key in ("score","dimensions","strengths","improvements","model_outline")):
            return value
    except (ValueError, TypeError):
        pass
    return None

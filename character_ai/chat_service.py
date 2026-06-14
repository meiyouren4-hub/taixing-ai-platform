"""Character AI chat service — orchestrates Brain + Memory + LLM.

POST /chat/character — chat with a character using all 6 brain layers.
"""
import os, httpx
from character_ai.character_brain import build_prompt

LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

def llm_call(prompt: str) -> str:
    if not LLM_KEY:
        return "[LLM not configured]"
    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {"model": LLM_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.8, "max_tokens": 512}
    resp = httpx.post(f"{LLM_URL}/chat/completions", headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

def chat_character(name: str, message: str, db=None) -> dict:
    from character_ai.memory import save_short_term, save_long_term, score_memory
    prompt = build_prompt(name, message, db)
    try:
        reply = llm_call(prompt)
    except Exception as e:
        return {"error": f"LLM call failed: {str(e)}"}
    save_short_term(name, "user", message, db)
    save_short_term(name, "assistant", reply, db)
    for role, content in [("user", message), ("assistant", reply)]:
        score = score_memory(content, context_hint=f"Character: {name}")
        if score["importance"] >= 5:
            save_long_term(character_name=name, content=content[:500], importance=score["importance"],
                           emotional_weight=score["emotional_weight"], memory_type=score["memory_type"],
                           tags=score.get("tags", []), source="chat", db=db)
    return {"character": name, "reply": reply}

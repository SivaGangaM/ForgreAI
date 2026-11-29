import requests, json, re

def ollama_status(base_url):
    try:
        r = requests.get(base_url.rstrip("/") + "/api/tags", timeout=2)
        r.raise_for_status()
        models = [m.get("name", "") for m in r.json().get("models", [])]
        return {"ok": True, "models": models}
    except Exception as e:
        return {"ok": False, "models": [], "error": str(e)}

def llm_generate(prompt, model="llama3.2", base_url="http://localhost:11434", temperature=0.1):
    payload = {"model": model, "prompt": prompt, "stream": False,
               "options": {"temperature": temperature}}
    r = requests.post(base_url.rstrip("/") + "/api/generate", json=payload, timeout=180)
    r.raise_for_status()
    return r.json().get("response", "").strip()

def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end+1])
    start, end = text.find("["), text.rfind("]")
    if start >= 0 and end > start:
        return json.loads(text[start:end+1])
    raise ValueError("No JSON object/array found")

def try_llm(prompt, model, base_url):
    try:
        return llm_generate(prompt, model, base_url), True
    except Exception:
        return "", False

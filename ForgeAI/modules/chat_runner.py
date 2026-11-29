from .documents import chunk_documents
from .retrieval import retrieve
from .llm import try_llm

def answer_question(question, definition, docs, model="llama3.2", base_url="http://localhost:11434"):
    chunks = chunk_documents(docs,
        chunk_size=definition.get("retrieval", {}).get("chunk_size", 900),
        overlap=definition.get("retrieval", {}).get("chunk_overlap", 120))
    top_k = definition.get("retrieval", {}).get("top_k", 4)
    found = retrieve(question, chunks, top_k=top_k)
    if not found or found[0]["score"] < 0.035:
        return {"answer": "I cannot answer that from the available documents. The retrieved evidence does not sufficiently support an answer.",
                "sources": [], "refused": True}
    context = "\n\n".join(f"[Source: {c['source']}]\n{c['text']}" for c in found)
    prompt = f"""{definition.get('system_prompt', 'Answer only from context and cite sources.')}
Question: {question}
Retrieved context:
{context}
Answer clearly. Cite source filenames. If evidence is insufficient, refuse. Do not invent details."""
    raw, ok = try_llm(prompt, model, base_url)
    if ok and raw:
        return {"answer": raw, "sources": list(dict.fromkeys(c["source"] for c in found)),
                "refused": any(x in raw.lower() for x in ["cannot answer from", "not provided in", "insufficient information", "don't have enough information"])}
    # Safe fallback: return evidence excerpts rather than hallucinate an answer.
    best = found[:2]
    answer = "I found potentially relevant passages, but no language model is available to synthesize them safely:\n\n"
    answer += "\n\n".join(f"- {c['text'][:650]} [Source: {c['source']}]" for c in best)
    return {"answer": answer, "sources": list(dict.fromkeys(c["source"] for c in best)), "refused": False}

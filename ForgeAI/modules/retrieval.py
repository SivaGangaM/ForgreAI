import re, math
STOP = set("the a an and or is are was were to of in on for with from what when where who how can could would should do does did tell me about please".split())

def tokens(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]

def retrieve(query, chunks, top_k=4):
    q = set(tokens(query))
    scored = []
    for c in chunks:
        words = tokens(c["text"])
        if not words:
            continue
        unique = set(words)
        overlap = len(q & unique)
        coverage = overlap / max(1, len(q))
        density = overlap / max(1, math.sqrt(len(unique)))
        score = coverage * 0.75 + density * 0.25
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"score": round(s, 4), **c} for s, c in scored[:top_k]]

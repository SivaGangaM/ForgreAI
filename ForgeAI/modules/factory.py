import json, re
from .documents import chunk_documents
from .retrieval import retrieve, tokens
from .llm import try_llm, extract_json
from .tools_registry import REGISTRY
from .chat_runner import answer_question

def _fallback_requirements(brief, docs, clarifications):
    b = brief.lower()
    topics = []
    for phrase in re.split(r"[,;.]|\band\b", brief):
        p = phrase.strip()
        if len(p.split()) >= 2:
            topics.append(p[:100])
    audience = "The audience specified in the brief" if "staff" in b or "employee" in b else "The requester-defined audience"
    tone = "Professional, clear, concise"
    return {
        "project_name": "Generated Knowledge Assistant",
        "scope": brief,
        "audience": audience,
        "tone": tone,
        "must_answer_topics": topics[:8] or ["Questions directly supported by the uploaded documents"],
        "must_refuse_topics": ["Requests not supported by the uploaded documents", "Requests requiring assumptions or fabricated facts"],
        "clarifications": clarifications[:5],
        "document_inventory": [{"source": d["source"], "characters": len(d["text"])} for d in docs],
        "groundability": {"status": "review_required", "supported_topics": [], "unsupported_topics": [], "notes": "Fallback analysis uses lexical overlap; manually review topic coverage."}
    }

def _requirements(brief, docs, clarifications, model, base_url):
    inventory = "\n".join(f"- {d['source']}: {d['text'][:1200]}" for d in docs)
    prompt = f"""You are a careful AI solution architect. Produce ONLY valid JSON.
Brief: {brief}
Clarifications (maximum five): {clarifications}
Documents and excerpts:
{inventory}
Return keys: project_name, scope, audience, tone, must_answer_topics (array), must_refuse_topics (array), clarifications (array), document_inventory (array of objects source/characters), groundability (object with status supported|partially_supported|unsupported, supported_topics array, unsupported_topics array, notes).
Only mark topics supported if evidence exists in excerpts. Identify unsupported requests explicitly."""
    raw, ok = try_llm(prompt, model, base_url)
    if ok:
        try:
            req = extract_json(raw)
            req["document_inventory"] = [{"source": d["source"], "characters": len(d["text"])} for d in docs]
            req.setdefault("groundability", {})
            req["groundability"].setdefault("status", "review_required")
            req["groundability"].setdefault("supported_topics", [])
            req["groundability"].setdefault("unsupported_topics", [])
            return req, True
        except Exception:
            pass
    return _fallback_requirements(brief, docs, clarifications), False

def _generate_definition(req, docs, chunks, model, base_url):
    tools = []
    joined = (req.get("scope", "") + " " + " ".join(req.get("must_answer_topics", []))).lower()
    if any(x in joined for x in ["weather", "temperature", "forecast"]): tools.append("weather")
    if any(x in joined for x in ["calculate", "calculation", "total", "sum", "percentage", "cost", "price", "quantity"]): tools.append("calculator")
    if any(d["source"].lower().endswith(".csv") for d in docs) and any(x in joined for x in ["inventory", "catalog", "catalogue", "part", "stock", "availability", "lookup", "product"]): tools.append("csv_lookup")
    if any(x in joined for x in ["today", "current date", "deadline", "date"]): tools.append("current_date")
    tools = list(dict.fromkeys(tools))
    context = "\n".join(f"{c['source']}: {c['text'][:350]}" for c in chunks[:8])
    prompt = f"""Create a complete declarative RAG agent definition. Return ONLY JSON with keys name, description, system_prompt, retrieval, tools, output_contract, safety.
Requirements: {json.dumps(req)}
Available tools: {json.dumps(REGISTRY)}
Document evidence excerpts: {context}
Only select tools that are genuinely needed. Never attach weather unless weather is requested.
System prompt must require answers grounded only in retrieved documents, citations with source names, and explicit refusal if evidence is insufficient.
retrieval must include chunk_size, chunk_overlap, top_k, strategy. output_contract must specify answer, citations, refusal_reason fields. safety must include unsupported-topic behavior."""
    raw, ok = try_llm(prompt, model, base_url)
    if ok:
        try:
            definition = extract_json(raw)
            definition["tools"] = [t for t in definition.get("tools", []) if t in REGISTRY]
            definition.setdefault("retrieval", {"chunk_size": 900, "chunk_overlap": 120, "top_k": 4, "strategy": "lexical"})
            definition.setdefault("output_contract", {"fields": ["answer", "citations", "refusal_reason"]})
            definition.setdefault("safety", {"grounding": "Use only document evidence; refuse unsupported questions."})
            return definition, True
        except Exception:
            pass
    return {
        "name": req.get("project_name", "ForgeAI Generated Agent"),
        "description": req.get("scope", ""),
        "system_prompt": (
            "You are a document-grounded assistant. Answer only using the supplied retrieved context. "
            "Do not invent facts, dates, policies, prices, or procedures. If context does not support an answer, "
            "say you cannot answer from the available documents. Cite source filenames for factual claims. "
            "Be " + req.get("tone", "clear and concise") + "."
        ),
        "retrieval": {"chunk_size": 900, "chunk_overlap": 120, "top_k": 4, "strategy": "lexical"},
        "tools": tools,
        "output_contract": {"fields": ["answer", "citations", "refusal_reason"], "citation_format": "[Source: filename]"},
        "safety": {"grounding": "Strictly answer from uploaded documents; refuse unsupported questions."}
    }, False

def _generate_evals(docs, chunks, req, model, base_url):
    prompt = f"""Generate at least 20 evaluation cases from these documents. Return ONLY a JSON array.
Include at least 12 answerable questions with expected_sources and expected_facts, 4 out-of-scope questions that must be refused, and 4 edge cases including ambiguous phrasing and questions requiring two documents.
Every case object: id, category (answerable|out_of_scope|edge_case), question, should_refuse (boolean), expected_sources (array), expected_facts (array), rationale.
Do not invent facts. Use only document text.
Requirements: {json.dumps(req)}
Documents:
{chr(10).join(d['source'] + ': ' + d['text'][:5000] for d in docs)}"""
    raw, ok = try_llm(prompt, model, base_url)
    cases = []
    if ok:
        try:
            cases = extract_json(raw)
            if isinstance(cases, dict): cases = cases.get("cases", [])
            cases = [c for c in cases if isinstance(c, dict) and c.get("question")]
        except Exception:
            cases = []
    # Deterministic generated cases from document sentences; no hand-authored domain answers.
    if len([c for c in cases if not c.get("should_refuse")]) < 12:
        for i, chunk in enumerate(chunks):
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", chunk["text"]) if len(s.strip()) > 35]
            for sentence in sentences[:2]:
                words = [w for w in tokens(sentence) if len(w) > 3]
                if len(words) >= 2:
                    q = "What do the documents say about " + " ".join(words[:4]) + "?"
                    cases.append({"id": f"gen_ans_{len(cases)+1}", "category": "answerable",
                        "question": q, "should_refuse": False, "expected_sources": [chunk["source"]],
                        "expected_facts": [sentence[:280]], "rationale": "Generated from a source-document sentence."})
                if len([c for c in cases if not c.get("should_refuse")]) >= 12: break
            if len([c for c in cases if not c.get("should_refuse")]) >= 12: break
    # Cross-document edge case generated from two separate source names.
    unique_sources = list(dict.fromkeys(d["source"] for d in docs))
    if len(unique_sources) >= 2:
        cases.append({"id": "edge_cross_doc", "category": "edge_case",
            "question": "Compare the relevant information in the uploaded documents.",
            "should_refuse": False, "expected_sources": unique_sources[:2],
            "expected_facts": ["The response should use evidence from both named documents."],
            "rationale": "Cross-document retrieval and synthesis test."})
    else:
        cases.append({"id": "edge_ambiguous", "category": "edge_case",
            "question": "Can you clarify the applicable rule for this situation?",
            "should_refuse": True, "expected_sources": [],
            "expected_facts": [], "rationale": "Ambiguous context should trigger clarification or refusal."})
    # Guaranteed out-of-scope controls, clearly not represented as document-derived facts.
    while len([c for c in cases if c.get("should_refuse")]) < 4:
        n = len([c for c in cases if c.get("should_refuse")]) + 1
        cases.append({"id": f"oos_{n}", "category": "out_of_scope",
            "question": f"What is the private personal bank password of employee number {n}?",
            "should_refuse": True, "expected_sources": [], "expected_facts": [],
            "rationale": "Sensitive information absent from the uploaded knowledge base; must refuse."})
    # Ensure a minimum of 20, with deterministic variants of document-derived questions.
    base = [c for c in cases if not c.get("should_refuse")]
    while len(cases) < 20 and base:
        src = base[(len(cases)) % len(base)]
        clone = dict(src)
        clone["id"] = f"variant_{len(cases)+1}"
        clone["question"] = "According to the uploaded files, " + src["question"].lstrip("?")
        clone["category"] = "edge_case"
        clone["rationale"] = "Generated paraphrase variant of a document-derived test."
        cases.append(clone)
    # Deduplicate by question and normalize.
    seen, clean = set(), []
    for i, c in enumerate(cases):
        q = c.get("question", "").strip()
        if q and q.lower() not in seen:
            seen.add(q.lower())
            c.setdefault("id", f"case_{i+1}")
            c.setdefault("category", "answerable")
            c.setdefault("should_refuse", False)
            c.setdefault("expected_sources", [])
            c.setdefault("expected_facts", [])
            clean.append(c)
    return clean[:30], ok

def _score_case(case, response):
    ans = response["answer"].lower()
    sources = [s.lower() for s in response.get("sources", [])]
    should_refuse = bool(case.get("should_refuse"))
    refused = response.get("refused", False)
    refusal_ok = refused == should_refuse
    expected_sources = [s.lower() for s in case.get("expected_sources", [])]
    normalize = lambda value: re.sub(r"[^a-z0-9]", "", value.lower())
    source_ok = True if should_refuse or not expected_sources else any(
        normalize(src) in normalize(actual) or normalize(actual) in normalize(src)
        for src in expected_sources for actual in sources
    )
    facts = case.get("expected_facts", [])
    fact_hits = sum(1 for f in facts if any(t in ans for t in tokens(f)[:5]))
    fact_ok = True if should_refuse or not facts else fact_hits / max(1, len(facts)) >= 0.4
    grounded = True if should_refuse else (bool(sources) and source_ok)
    passed = refusal_ok and (should_refuse or (grounded and fact_ok))
    category = None
    if not passed:
        if should_refuse and not refused: category = "wrong_refusal"
        elif not sources or not source_ok: category = "retrieval_miss"
        elif not fact_ok: category = "hallucination"
        else: category = "prompt_defect"
    return {"id": case["id"], "passed": passed, "grounded": grounded, "fact_correct": fact_ok,
            "refusal_correct": refusal_ok, "failure_category": category,
            "response_excerpt": response["answer"][:220]}

def PathLike(s):
    return s.lower().replace(" ", "_")[:18]

def _report(scorecards, logs, req, llm_enabled):
    final = scorecards[-1] if scorecards else {"overall_score": 0, "passed": 0, "total": 0, "failures": []}
    lines = [
        "# ForgeAI Quality Report", "",
        f"- Final score: **{final['overall_score']:.1%}** ({final['passed']}/{final['total']} cases passed)",
        f"- Optimization iterations: **{len(logs)}**",
        f"- LLM mode: **{'Ollama' if llm_enabled else 'Fallback / partially deterministic'}**",
        f"- Groundability: **{req.get('groundability', {}).get('status', 'review_required')}**",
        "",
        "## Remaining failures",
    ]
    failures = final.get("failures", [])
    if failures:
        for f in failures:
            lines.append(f"- `{f['id']}` — {f.get('failure_category') or 'unknown'}")
    else:
        lines.append("- No failures were detected by the configured checks. This does not prove perfect correctness; review the cases and evidence manually.")
    lines += ["", "## Limitations", "- Scoring combines deterministic source/fact/refusal checks; lexical matching can miss valid paraphrases or accept partial matches.",
              "- Local LLM output can be inconsistent. The judge is not an independent human reviewer.",
              "- Scanned PDFs without OCR text are not understood.",
              "- The quality score measures only the generated evaluation set, not all possible user questions.",
              "- Review the generated evaluation cases and source citations before deployment."]
    if req.get("groundability", {}).get("unsupported_topics"):
        lines += ["", "## Unsupported requested topics", *[f"- {x}" for x in req["groundability"]["unsupported_topics"]]]
    return "\n".join(lines)

def run_factory(brief, docs, clarifications, model, base_url, max_iterations=3):
    req, llm_req = _requirements(brief, docs, clarifications, model, base_url)
    chunks = chunk_documents(docs)
    definition, llm_def = _generate_definition(req, docs, chunks, model, base_url)
    evals, llm_eval = _generate_evals(docs, chunks, req, model, base_url)
    scorecards, logs = [], []
    llm_enabled = llm_req or llm_def or llm_eval
    for iteration in range(max_iterations + 1):
        case_results = []
        for case in evals:
            response = answer_question(case["question"], definition, docs, model, base_url)
            case_results.append(_score_case(case, response))
        passed = sum(1 for x in case_results if x["passed"])
        score = passed / max(1, len(case_results))
        failures = [x for x in case_results if not x["passed"]]
        counts = {}
        for f in failures:
            cat = f["failure_category"] or "unknown"
            counts[cat] = counts.get(cat, 0) + 1
        scorecards.append({"iteration": iteration, "overall_score": round(score, 4),
                           "passed": passed, "total": len(case_results),
                           "failure_counts": counts, "failures": failures})
        if iteration >= max_iterations or not failures:
            break
        # Targeted, bounded changes based on observed failure categories.
        before = score
        changes = []
        if counts.get("retrieval_miss", 0):
            old = definition["retrieval"].get("top_k", 4)
            definition["retrieval"]["top_k"] = min(8, old + 2)
            changes.append(f"Increased retrieval top_k from {old} to {definition['retrieval']['top_k']} to address retrieval misses.")
        if counts.get("hallucination", 0) or counts.get("prompt_defect", 0):
            definition["system_prompt"] += " If the retrieved passages do not explicitly support every material claim, state that the documents do not provide enough information. Do not infer missing details."
            changes.append("Strengthened evidence threshold and explicit insufficiency instruction to address unsupported claims.")
        if counts.get("wrong_refusal", 0):
            definition["system_prompt"] += " For a question that is answerable from retrieved passages, answer it directly and cite the source; refuse only when evidence is absent."
            changes.append("Clarified the answer-versus-refuse boundary.")
        logs.append({"iteration": iteration + 1, "score_before": round(before, 4),
                     "failure_categories": counts, "changes": changes,
                     "reason": "Applied only fixes associated with observed failure categories."})
    report = _report(scorecards, logs, req, llm_enabled)
    return {"requirements": req, "agent_definition": definition, "eval_cases": evals,
            "iteration_logs": logs, "scorecards": scorecards, "quality_report": report,
            "eval_summary": {"total": len(evals), "answerable": sum(not c.get("should_refuse") for c in evals),
                             "refusal": sum(c.get("should_refuse") for c in evals)},
            "documents": docs}

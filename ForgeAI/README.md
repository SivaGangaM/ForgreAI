# ForgeAI — The Agent That Builds Agents

ForgeAI is a Python + Streamlit prototype that turns a short brief and uploaded knowledge documents into a declarative RAG agent, generates an evaluation set, scores it, applies up to three targeted optimization passes, and saves auditable artifacts.

## Quick start (Windows PowerShell)

Requirements: Python 3.10+, Ollama (recommended).

```powershell
cd ForgeAI
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Install and start a local model:

```powershell
ollama pull llama3.2
ollama serve
```

In another PowerShell window:

```powershell
cd ForgeAI
.venv\Scripts\Activate.ps1
streamlit run main.py
```

Open `http://localhost:8501`.

If PowerShell blocks activation, use:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

## Features mapped to the assignment

1. **Intake interviewer:** brief + document inventory + up to five clarification answers.
2. **Groundability guard:** requirements stage records supported and unsupported topics; unsupported requests are highlighted.
3. **Agent generator:** outputs system prompt, retrieval settings, selected tools, output contract, and safety rules.
4. **Eval generator:** creates at least 20 cases from document text; includes answerable, refusal, ambiguous, and cross-document cases. The prompts are committed in `prompts/`.
5. **Judge:** per-case grounded/source, expected-fact, and refusal checks. Deterministic checks reduce reliance on LLM-as-judge.
6. **Critic–optimizer:** maximum three iterations; targeted retrieval/prompt changes and logs.
7. **Honest reporting:** scorecards, remaining failures, limitations, and unsupported topics.
8. **Runnable product:** generic chat runner loads the generated definition.
9. **Two demonstrations:** create and commit two complete run folders (instructions below).

## Tool registry

- `csv_lookup`: searches uploaded CSV rows.
- `calculator`: safe arithmetic evaluator.
- `weather`: keyless Open-Meteo current weather API.
- `current_date`: system date.

The generator attaches tools based on the brief and uploaded data. Inspect `agent_definition.json` to verify tool selection. Tools are not attached merely because they exist.

## Complete the two required demo runs

The repository includes the reusable factory but does not fabricate demo evidence. Run two real demos in the UI and keep the generated `runs/` folders:

**Demo A — HR policy assistant**
- Brief: "Build an assistant for shore staff that answers questions about leave, attendance, working hours, and employee benefits using only the uploaded HR policies. It must refuse questions not covered by the policies."
- Upload two or three HR policy PDFs (public or your own synthesized documents).

**Demo B — Ship-spares procurement assistant**
- Brief: "Build an assistant for procurement staff that answers spare-part availability, specifications, and supplier pricing questions using the uploaded catalogue and supplier documents. Use CSV lookup when appropriate and refuse unsupported claims."
- Upload a catalogue CSV and one or two supplier PDFs/TXT files.

Each run saves:
- `requirements.json`
- `agent_definition.json`
- `generated_evals.json`
- `iteration_logs.json`
- `scorecards.json`
- `quality_report.md`
- `documents/` extracted source text
- `complete_run.zip`

Commit both run folders to your Git repository. Do not hand-write or fake scores. The app generates the evaluation cases and scorecards at runtime.

## CLI / generic runner

The Streamlit chat tab is the minimal generic runner. The reusable function is:
```python
from modules.chat_runner import answer_question
response = answer_question(question, agent_definition, docs)
print(response["answer"])
```

## Limitations and review checklist

- Scanned/image-only PDFs need OCR before upload.
- Built-in fallback mode is deterministic and safe-ish, but it is not a substitute for Ollama. For a live review, ensure the model is installed and the Ollama service is running.
- The lexical retriever is intentionally lightweight and may miss semantic matches. A production upgrade would use embeddings + a vector store.
- The judge uses transparent deterministic heuristics, not a fully independent semantic verifier. Inspect test cases and evidence; scores are not a guarantee of correctness.
- Generated evals are imperfect. Ensure expected facts truly match the documents, especially if the model produces malformed or duplicated questions.
- Weather needs internet access. Other document operations are local.
- This is an assignment prototype, not a production HR/legal decision system.

## Suggested submission checklist

- [ ] Run both distinct demos and retain all generated artifacts.
- [ ] Confirm HR definition does not attach weather or unrelated tools.
- [ ] Confirm procurement definition attaches CSV lookup only when needed.
- [ ] Inspect at least 20 eval cases in each run.
- [ ] Review every failure and the optimizer log.
- [ ] Test an unsupported question and verify refusal.
- [ ] Test the generic chat runner with both generated definitions.
- [ ] Commit the full `runs/` artifacts and screenshots / short demo video if useful.

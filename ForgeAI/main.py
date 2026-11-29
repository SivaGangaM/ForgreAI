import streamlit as st
from pathlib import Path
import json, zipfile, io, os
from modules.documents import load_documents
from modules.factory import run_factory
from modules.chat_runner import answer_question
from modules.utils import save_run_artifacts, ensure_dirs
from modules.llm import ollama_status

st.set_page_config(page_title="ForgeAI | Agent Factory", page_icon="⚙️", layout="wide")
ensure_dirs()
st.title("⚙️ ForgeAI — The Agent That Builds Agents")
st.caption("Turn a brief and a document folder into a generated, evaluated, and improvable AI agent.")

with st.sidebar:
    st.header("Model configuration")
    model = st.text_input("Ollama model", value=os.getenv("OLLAMA_MODEL", "llama3.2"))
    base_url = st.text_input("Ollama URL", value=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    status = ollama_status(base_url)
    if status["ok"]:
        st.success(f"Ollama reachable. Models: {', '.join(status['models'][:5]) or 'none listed'}")
    else:
        st.warning("Ollama not reachable. Start Ollama and pull a model, or use the built-in fallback mode.")
    st.info("Recommended first setup: `ollama pull llama3.2`")

tab_build, tab_chat, tab_artifacts, tab_help = st.tabs(
    ["🏭 Build an agent", "💬 Run generated agent", "📦 Artifacts", "❔ Setup"]
)

with tab_build:
    st.subheader("1. Describe the agent you want")
    brief = st.text_area(
        "One-paragraph brief",
        placeholder="I need an assistant that answers HR policy questions for shore staff...",
        height=110,
    )
    uploads = st.file_uploader(
        "Upload the knowledge folder (PDF, DOCX, TXT, MD, CSV)",
        type=["pdf", "docx", "txt", "md", "csv"],
        accept_multiple_files=True,
    )
    st.markdown("#### 2. Intake interview")
    st.caption("ForgeAI inspects your brief and files. Add any clarifications below; no more than five are used.")
    clarifications = st.text_area(
        "Optional answers / clarifications (one per line)",
        placeholder="Audience: shore staff\nTone: professional and concise\nMust refuse: legal advice",
        height=90,
    )
    max_iter = st.slider("Maximum optimization iterations", 0, 3, 3)
    if st.button("🚀 Build, test and optimize agent", type="primary", use_container_width=True):
        if not brief.strip():
            st.error("Please enter a brief.")
        elif not uploads:
            st.error("Please upload at least one knowledge document.")
        else:
            with st.spinner("Reading documents and running the factory..."):
                docs, file_errors = load_documents(uploads)
                if file_errors:
                    for e in file_errors:
                        st.warning(e)
                if not docs:
                    st.error("No readable text found in the uploaded documents.")
                else:
                    result = run_factory(
                        brief=brief,
                        docs=docs,
                        clarifications=[x.strip() for x in clarifications.splitlines() if x.strip()][:5],
                        model=model,
                        base_url=base_url,
                        max_iterations=max_iter,
                    )
                    run_dir = save_run_artifacts(result, docs)
                    st.session_state["forgeai_latest"] = result
                    st.session_state["forgeai_run_dir"] = str(run_dir)
                    st.success(f"Factory run complete. Artifacts saved to: {run_dir}")
                    st.rerun()

    result = st.session_state.get("forgeai_latest")
    if result:
        st.divider()
        st.subheader("Factory result")
        score = result["scorecards"][-1]["overall_score"] if result.get("scorecards") else 0
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Final score", f"{score:.0%}")
        c2.metric("Evaluation cases", result["eval_summary"]["total"])
        c3.metric("Iterations", len(result["iteration_logs"]))
        c4.metric("Groundability", result["requirements"]["groundability"]["status"].title())
        if result["requirements"]["groundability"]["unsupported_topics"]:
            st.warning("Unsupported requested topics were detected: " + ", ".join(result["requirements"]["groundability"]["unsupported_topics"]))
        st.markdown("#### Requirements")
        st.json(result["requirements"])
        st.markdown("#### Final agent definition")
        st.json(result["agent_definition"])
        st.markdown("#### Scorecards")
        st.dataframe(result["scorecards"], use_container_width=True)
        st.markdown("#### Iteration log")
        st.json(result["iteration_logs"])
        st.markdown("#### Honest quality report")
        st.write(result["quality_report"])
        st.download_button(
            "Download complete run artifacts (ZIP)",
            data=Path(result["zip_path"]).read_bytes(),
            file_name="forgeai_run_artifacts.zip",
            mime="application/zip",
        )

with tab_chat:
    st.subheader("Chat with the generated agent")
    result = st.session_state.get("forgeai_latest")
    if not result:
        st.info("Build an agent first, or load an existing definition below.")
    else:
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        prompt = st.chat_input("Ask the generated agent a question...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                response = answer_question(
                    prompt, result["agent_definition"], result["documents"],
                    model=model, base_url=base_url
                )
                st.markdown(response["answer"])
                if response.get("sources"):
                    st.caption("Sources: " + ", ".join(response["sources"]))
            st.session_state.chat_history.append({"role": "assistant", "content": response["answer"]})

with tab_artifacts:
    st.subheader("Load an existing generated agent")
    uploaded_json = st.file_uploader("Choose agent_definition.json", type=["json"], key="load_agent")
    if uploaded_json:
        try:
            loaded = json.load(uploaded_json)
            st.session_state["loaded_definition"] = loaded
            st.success("Agent definition loaded.")
            st.json(loaded)
        except Exception as exc:
            st.error(f"Could not load JSON: {exc}")
    st.caption("Each factory run writes requirements, agent definition, generated evals, logs, scorecards, report, and document text into the runs/ folder.")
    st.markdown("#### Run a loaded definition with its knowledge documents")
    loaded_docs_files = st.file_uploader(
        "Upload the matching knowledge documents", type=["pdf", "docx", "txt", "md", "csv"],
        accept_multiple_files=True, key="loaded_docs"
    )
    loaded_question = st.text_input("Question for the loaded agent", key="loaded_question")
    if st.button("Run loaded agent", key="run_loaded_agent"):
        if not st.session_state.get("loaded_definition"):
            st.error("Load an agent_definition.json first.")
        elif not loaded_docs_files:
            st.error("Upload the documents used by this agent.")
        elif not loaded_question.strip():
            st.error("Enter a question.")
        else:
            loaded_docs, errs = load_documents(loaded_docs_files)
            for e in errs:
                st.warning(e)
            if loaded_docs:
                answer = answer_question(loaded_question, st.session_state["loaded_definition"],
                                         loaded_docs, model=model, base_url=base_url)
                st.markdown("**Answer**")
                st.write(answer["answer"])
                st.caption("Sources: " + (", ".join(answer["sources"]) or "None") +
                           (" | Refused" if answer["refused"] else ""))

with tab_help:
    st.markdown("""
### Windows quick start

1. Install **Python 3.10 or newer** and install [Ollama](https://ollama.com/).
2. Open PowerShell in the extracted `ForgeAI` folder.
3. Run:

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
ollama pull llama3.2
ollama serve
```

4. Open a second PowerShell window in the same folder and run:

```powershell
.venv\\Scripts\\Activate.ps1
streamlit run main.py
```

5. Open the local Streamlit URL shown in the terminal (normally `http://localhost:8501`).

### Important

- ForgeAI can run without Ollama using deterministic fallback generation and judging, but the LLM-backed mode is recommended for the assignment review.
- The fallback is not equivalent to a capable language model. The quality report records when fallback mode is used.
- Do not claim a perfect score. Review the generated test set and report before submission.
- The app processes uploaded documents locally. Weather is the only registry tool that calls a public HTTP API, and it is attached only when the brief requests weather.
""")

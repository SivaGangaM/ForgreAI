# ForgeAI – AI Agent Factory

**From documents to intelligent AI agents — build, test, and optimize with ForgeAI.**

## 🚀 Overview

ForgeAI is an AI-powered Agent Factory designed to simplify the creation of specialized AI agents. It transforms user requirements and uploaded documents into intelligent, task-specific assistants.

By combining Large Language Models (LLMs), document-based retrieval, and automated evaluation, ForgeAI provides a structured workflow to generate, test, and improve AI agents through an interactive interface.

## ✨ Key Features

- **AI Agent Generation:** Create specialized AI agents based on user requirements.
- **Document-Based Knowledge:** Generate responses using information extracted from uploaded documents.
- **Intelligent Retrieval:** Retrieve relevant document content to support accurate responses.
- **Agent Evaluation:** Evaluate generated agents based on their performance.
- **Agent Optimization:** Improve agent instructions and responses through optimization.
- **Interactive Interface:** Manage the agent creation and testing workflow through Streamlit.
- **Local LLM Integration:** Use Ollama to run language models locally.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| Streamlit | Interactive user interface |
| Ollama | Local LLM integration |
| LangChain / Retrieval components | Document-based knowledge retrieval |
| Pandas | Data handling |

## 📂 Project Structure

```text
ForgeAI/
│
├── main.py
├── modules/
│   ├── chat_runner.py
│   ├── documents.py
│   ├── factory.py
│   ├── llm.py
│   ├── retrieval.py
│   ├── tools_registry.py
│   └── utils.py
│
├── prompts/
│   ├── agent_generator_prompt.txt
│   ├── eval_generator_prompt.txt
│   ├── optimizer_prompt.txt
│   └── requirements_prompt.txt
│
├── sample_documents/
│   └── sample_inventory.csv
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/SivaGangaM/ForgeAI.git
cd ForgeAI
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Ollama

Install Ollama and pull a supported language model.

Example:

```bash
ollama pull llama3.2
```

Ensure Ollama is running locally.

### 5. Configure Environment Variables

Create a `.env` file using `.env.example` as a reference.

Configure the Ollama settings:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

Use a model that is available in your Ollama installation.

### 6. Run the Application

```bash
streamlit run main.py
```

Open the local Streamlit URL displayed in your terminal, usually:

`http://localhost:8501`

## 💡 Example Use Case

**HR Policy Assistant**

Upload an HR policy document and generate an AI assistant capable of answering employee questions based on the document's contents.

For example:

- What is the company's attendance policy?
- What should employees do if they expect to be absent?
- What leave policies are specified in the handbook?

The assistant uses document-based retrieval to provide relevant answers rather than relying only on general model knowledge.

## 🎯 Project Objective

The primary objective of ForgeAI is to make AI agent development more accessible by bringing agent generation, document grounding, evaluation, and optimization into a unified workflow.

## 🎥 Project Demonstration

Watch the complete 5-minute working demonstration of ForgeAI – AI Agent Factory.

**[▶ Watch ForgeAI Working Demo](https://drive.google.com/file/d/1-Xqb-gxdSc95qMQ8h3XhjkEYrQgnozB1/view?usp=drivesdk)**

The demonstration covers:
- AI Agent Generation
- Document Upload and Processing
- Document-Based Question Answering
- Agent Evaluation
- Agent Optimization

## 👩‍💻 Author

**SivaGanga M**

GitHub: [SivaGangaM](https://github.com/SivaGangaM)

---

*ForgeAI — Build smarter agents. Ground them in knowledge. Improve them continuously.*

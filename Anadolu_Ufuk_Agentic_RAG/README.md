# Anadolu Ufuk Bankası – Agentic RAG Chatbot

Local-first Agentic RAG chatbot using:
- LLM: `llama3.2:3b`
- Embeddings: `nomic-embed-text`
- Vector database: ChromaDB
- Orchestration: LangGraph
- UI: Streamlit

## 1. Requirements
- Python 3.10+
- Ollama installed and running

Pull the models:

```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text
ollama list
```

## 2. Install Python dependencies

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install:
```bash
pip install -r requirements.txt
```

## 3. Run

From the project directory:

```bash
streamlit run app.py
```

The browser opens the chatbot. On first run, the app reads the documents in `data/TXT`
and `data/PDF`, chunks them, creates embeddings locally, and stores them in `chroma_db`.

## 4. Agentic workflow

1. **Router**: decides whether retrieval is needed. Bank/policy questions default to retrieval.
2. **Retriever**: searches the ChromaDB index for the top 5 chunks.
3. **Relevance grader**: LLM checks whether retrieved chunks actually answer the question.
4. **Query rewriter**: if chunks are irrelevant, rewrites the search query and retries once.
5. **Answer generator**: answers from retrieved context and labels source chunks.

## 5. Dataset

The `data` folder contains the generated fictional Anadolu Ufuk Bankası dataset.
TXT files are preferred when a matching TXT and PDF exist, to avoid indexing duplicate
versions of the same document. A PDF is loaded when no matching TXT file exists.

## 6. Important notes

- This is a learning/demo project, not a production banking system.
- The dataset is fictional and must not be treated as actual Turkish legislation.
- Llama 3.2 3B is a small model; its router and relevance grading can make mistakes.
- Retrieval scores are not exposed as probabilities. Chroma distances are lower-is-better.
- To re-index after changing documents, use the sidebar button or delete `chroma_db`.

import json
import re
from pathlib import Path
from typing import TypedDict, List, Dict, Any

import streamlit as st
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langgraph.graph import StateGraph, START, END

# -------------------- CONFIG --------------------
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
PERSIST_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "anadolu_ufuk_bankasi"

LLM_MODEL = "llama3.2:3b"
EMBED_MODEL = "nomic-embed-text"

llm = ChatOllama(model=LLM_MODEL, temperature=0)
embedding_model = OllamaEmbeddings(model=EMBED_MODEL)

# -------------------- DOCUMENT INGESTION --------------------
def load_source_documents() -> List[Document]:
    """Load TXT files where available; use PDF only if its TXT twin is absent."""
    txt_dir = DATA_DIR / "TXT"
    pdf_dir = DATA_DIR / "PDF"
    docs: List[Document] = []

    txt_stems = set()
    if txt_dir.exists():
        for path in sorted(txt_dir.glob("*.txt")):
            txt_stems.add(path.stem.lower())
            try:
                loaded = TextLoader(str(path), encoding="utf-8").load()
                for d in loaded:
                    d.metadata.update({
                        "source": path.name,
                        "document_type": "TXT",
                        "document_title": path.stem
                    })
                docs.extend(loaded)
            except Exception as exc:
                st.warning(f"TXT okunamadı: {path.name} — {exc}")

    if pdf_dir.exists():
        for path in sorted(pdf_dir.glob("*.pdf")):
            if path.stem.lower() in txt_stems:
                continue
            try:
                loaded = PyPDFLoader(str(path)).load()
                for d in loaded:
                    d.metadata.update({
                        "source": path.name,
                        "document_type": "PDF",
                        "document_title": path.stem
                    })
                docs.extend(loaded)
            except Exception as exc:
                st.warning(f"PDF okunamadı: {path.name} — {exc}")

    return docs


@st.cache_resource(show_spinner="Dokümanlar hazırlanıyor ve vektör veritabanı kontrol ediliyor...")
def get_vectorstore():
    PERSIST_DIR.mkdir(parents=True, exist_ok=True)
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(PERSIST_DIR),
        embedding_function=embedding_model,
    )

    if vectorstore._collection.count() == 0:
        raw_docs = load_source_documents()
        if not raw_docs:
            raise RuntimeError(
                f"Doküman bulunamadı. Beklenen klasörler: {DATA_DIR / 'TXT'} ve {DATA_DIR / 'PDF'}"
            )

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=900,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = splitter.split_documents(raw_docs)

        # Stable IDs help avoid accidental duplicate chunks if ingestion is rerun.
        ids = [f"chunk-{i}" for i in range(len(chunks))]
        vectorstore.add_documents(chunks, ids=ids)

    return vectorstore


# -------------------- HELPERS --------------------
def extract_json(text: str) -> Dict[str, Any]:
    """Parse JSON even if the local model wraps it in markdown."""
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


def format_context(docs: List[Document]) -> str:
    parts = []
    for i, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "Bilinmeyen kaynak")
        page = doc.metadata.get("page")
        page_text = f", sayfa {int(page) + 1}" if page is not None else ""
        title = doc.metadata.get("document_title", source)
        parts.append(
            f"[KAYNAK {i}: {title} | {source}{page_text}]\n{doc.page_content}"
        )
    return "\n\n---\n\n".join(parts)


def unique_sources(docs: List[Document]) -> List[str]:
    sources = []
    for doc in docs:
        source = doc.metadata.get("source", "Bilinmeyen kaynak")
        page = doc.metadata.get("page")
        label = f"{source} (sayfa {int(page) + 1})" if page is not None else source
        if label not in sources:
            sources.append(label)
    return sources


# -------------------- AGENTIC RAG GRAPH --------------------
class RAGState(TypedDict, total=False):
    question: str
    route: str
    search_query: str
    docs: List[Document]
    attempts: int
    relevant: bool
    answer: str
    reason: str


def route_question(state: RAGState) -> Dict[str, Any]:
    prompt = f"""
Sen bir banka mevzuatı chatbot'unun yönlendirme ajanısın.
Kullanıcı sorusunun bankacılık dokümanlarında arama gerektirip gerektirmediğine karar ver.

Kurallar:
- Bankacılık, kredi, müşteri, hesap, fraud, AML, KYC, veri, işlem, şikayet,
  yaptırım veya mevzuat sorularında RETRIEVE seç.
- Selamlama, teşekkür veya sistemin nasıl çalıştığı gibi sorularda DIRECT seç.
- Emin değilsen RETRIEVE seç.

Soru: {state['question']}

Sadece şu JSON formatında cevap ver:
{{"route":"RETRIEVE veya DIRECT","search_query":"arama için kısa sorgu"}}
"""
    result = llm.invoke(prompt).content
    parsed = extract_json(result)
    route = str(parsed.get("route", "RETRIEVE")).upper()
    if route not in {"DIRECT", "RETRIEVE"}:
        route = "RETRIEVE"
    query = str(parsed.get("search_query") or state["question"])
    return {"route": route, "search_query": query, "attempts": 0}


def retrieve_documents(state: RAGState) -> Dict[str, Any]:
    vectorstore = get_vectorstore()
    docs_with_scores = vectorstore.similarity_search_with_score(
        state.get("search_query", state["question"]), k=5
    )
    # Chroma distance: lower is closer. Keep top results; LLM grader decides relevance.
    docs = [doc for doc, score in docs_with_scores]
    return {"docs": docs}


def grade_documents(state: RAGState) -> Dict[str, Any]:
    docs = state.get("docs", [])
    if not docs:
        return {"relevant": False, "reason": "Retriever sonuç döndürmedi."}

    context = format_context(docs)
    prompt = f"""
Bir bankacılık RAG sisteminde retrieval kalite kontrol ajanısın.
Verilen parçaların kullanıcının sorusunu cevaplamak için anlamlı ve ilgili olup olmadığını değerlendir.
Sadece konu kelimelerinin benzemesi yeterli değil; içerik soruya gerçekten yardımcı olmalı.

Soru: {state['question']}
Doküman parçaları:
{context[:10000]}

Sadece JSON döndür:
{{"relevant": true veya false, "reason": "kısa gerekçe"}}
"""
    parsed = extract_json(llm.invoke(prompt).content)
    relevant = parsed.get("relevant", False)
    if isinstance(relevant, str):
        relevant = relevant.strip().lower() == "true"
    return {"relevant": bool(relevant), "reason": str(parsed.get("reason", ""))}


def rewrite_query(state: RAGState) -> Dict[str, Any]:
    prompt = f"""
Aşağıdaki soruyu bankacılık dokümanlarında daha iyi bulunabilecek şekilde yeniden yaz.
Anlamı değiştirme. Eş anlamlı mevzuat terimleri ve önemli anahtar kelimeler ekleyebilirsin.
Yalnızca yeni arama sorgusunu döndür.

Kullanıcı sorusu: {state['question']}
Önceki arama: {state.get('search_query', '')}
"""
    new_query = llm.invoke(prompt).content.strip().strip('"')
    return {
        "search_query": new_query or state["question"],
        "attempts": state.get("attempts", 0) + 1
    }


def generate_answer(state: RAGState) -> Dict[str, Any]:
    if state.get("route") == "DIRECT":
        prompt = f"""
Sen Anadolu Ufuk Bankası için Türkçe konuşan yardımcı bir asistansın.
Kısa ve nazik cevap ver. Banka politikası veya mevzuat hakkında kaynak olmadan
kesin bilgi verme; böyle bir soruysa dokümanlarda arama yapman gerektiğini belirt.

Kullanıcı: {state['question']}
"""
        return {"answer": llm.invoke(prompt).content}

    docs = state.get("docs", [])
    if not docs or not state.get("relevant", False):
        return {
            "answer": (
                "Bu soruyu mevcut bilgi tabanındaki dokümanlarla güvenilir biçimde "
                "yanıtlayacak yeterli ve ilgili bilgi bulamadım. Daha spesifik bir "
                "soru sorabilir veya ilgili dokümanın eklenmesini sağlayabilirsin."
            )
        }

    context = format_context(docs)
    prompt = f"""
Sen Anadolu Ufuk Bankası için çalışan bir bankacılık mevzuatı asistanısın.
Yalnızca aşağıdaki kaynak parçalarındaki bilgilere dayanarak cevap ver.

Kesin kurallar:
1. Kaynakta olmayan mevzuat maddesi, tarih, oran, süre veya yükümlülük uydurma.
2. Bilgi yetersizse açıkça "Mevcut dokümanlarda bu bilgi bulunmuyor" de.
3. Cevabı Türkçe, anlaşılır ve mümkünse maddeler halinde yaz.
4. Önemli iddiaların sonunda [KAYNAK 1] gibi kaynak numarası kullan.
5. Bu veri setinin eğitim/test amacıyla hazırlanmış kurgusal dokümanlar olduğunu
   unutma; gerçek hukuki veya düzenleyici tavsiye olarak sunma.

Kullanıcı sorusu:
{state['question']}

Kaynak dokümanlar:
{context}

Yanıt:
"""
    return {"answer": llm.invoke(prompt).content}


def build_graph():
    graph = StateGraph(RAGState)
    graph.add_node("route", route_question)
    graph.add_node("retrieve", retrieve_documents)
    graph.add_node("grade", grade_documents)
    graph.add_node("rewrite", rewrite_query)
    graph.add_node("answer", generate_answer)

    graph.add_edge(START, "route")
    graph.add_conditional_edges(
        "route",
        lambda s: "answer" if s.get("route") == "DIRECT" else "retrieve",
        {"answer": "answer", "retrieve": "retrieve"}
    )
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges(
        "grade",
        lambda s: (
            "answer" if s.get("relevant") or s.get("attempts", 0) >= 1
            else "rewrite"
        ),
        {"answer": "answer", "rewrite": "rewrite"}
    )
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("answer", END)
    return graph.compile()


# -------------------- STREAMLIT UI --------------------
st.set_page_config(page_title="Anadolu Ufuk Bankası | Agentic RAG", page_icon="🏦", layout="wide")
st.title("🏦 Anadolu Ufuk Bankası – Agentic RAG Chatbot")
st.caption("Llama 3.2:3b + Nomic Embed Text + ChromaDB + LangGraph | Tamamen lokal")

with st.sidebar:
    st.header("Sistem ayarları")
    st.write(f"**LLM:** `{LLM_MODEL}`")
    st.write(f"**Embedding:** `{EMBED_MODEL}`")
    st.write("**Vector DB:** ChromaDB")
    st.write("**Agent:** LangGraph")
    if st.button("Vektör veritabanını yeniden oluştur"):
        if PERSIST_DIR.exists():
            shutil.rmtree(PERSIST_DIR)
        st.cache_resource.clear()
        st.success("Veritabanı silindi. Sayfayı yenileyince yeniden oluşturulacak.")
    st.info("İlk açılışta dokümanlar parçalanır ve embedding'leri oluşturulur.")

@st.cache_resource
def get_agent():
    return build_graph()

try:
    vectorstore = get_vectorstore()
    st.sidebar.success(f"İndekslenen parça sayısı: {vectorstore._collection.count()}")
    agent = get_agent()
except Exception as exc:
    st.error(f"Sistem başlatılamadı: {exc}")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Kullanılan kaynaklar"):
                for source in message["sources"]:
                    st.write(f"- {source}")

question = st.chat_input("Bankacılık mevzuatı hakkında sorunuzu yazın...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Agent soruyu değerlendiriyor, dokümanları arıyor..."):
            try:
                result = agent.invoke({
                    "question": question,
                    "search_query": question,
                    "attempts": 0
                })
                answer = result.get("answer", "Yanıt üretilemedi.")
                st.markdown(answer)

                sources = unique_sources(result.get("docs", [])) if result.get("route") == "RETRIEVE" and result.get("relevant") else []
                if sources:
                    with st.expander("Kullanılan kaynaklar"):
                        for source in sources:
                            st.write(f"- {source}")

                with st.expander("Agent çalışma izi"):
                    st.write(f"Yönlendirme: {result.get('route', 'N/A')}")
                    st.write(f"Arama sorgusu: {result.get('search_query', '')}")
                    st.write(f"Dokümanlar ilgili mi?: {result.get('relevant', 'N/A')}")
                    st.write(f"Yeniden arama sayısı: {result.get('attempts', 0)}")
                    st.write(f"Değerlendirme: {result.get('reason', '')}")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })
            except Exception as exc:
                st.error(f"Çalışma sırasında hata oluştu: {exc}")

if st.button("Sohbet geçmişini temizle"):
    st.session_state.messages = []
    st.rerun()

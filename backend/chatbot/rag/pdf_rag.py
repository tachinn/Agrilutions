from pathlib import Path


class PdfRagService:
    """LangChain-backed retriever for PDFs placed in the chatbot RAG files folder."""

    def __init__(self, pdf_dir):
        self.pdf_dir = Path(pdf_dir)
        self._fingerprint = None
        self._chunks = []
        self._vectorizer = None
        self._tfidf_matrix = None
        self._chunk_count = 0

    def retrieve(self, query, k=4):
        query = (query or "").strip()
        if not query:
            return {
                "context": "",
                "sources": [],
                "chunk_count": self._chunk_count
            }

        self._ensure_index()
        if not self._chunks or self._vectorizer is None or self._tfidf_matrix is None:
            return {
                "context": "",
                "sources": [],
                "chunk_count": self._chunk_count
            }

        query_vector = self._vectorizer.transform([query])
        scores = (self._tfidf_matrix @ query_vector.T).toarray().ravel()
        ranked_indexes = scores.argsort()[::-1]
        docs = [
            self._chunks[index]
            for index in ranked_indexes[:k]
            if scores[index] > 0
        ]

        sources = []
        context_blocks = []
        for index, doc in enumerate(docs, start=1):
            source_name = Path(doc.metadata.get("source", "PDF")).name
            page = doc.metadata.get("page")
            page_label = f"page {int(page) + 1}" if isinstance(page, int) else "page unknown"
            text = " ".join((doc.page_content or "").split())
            if not text:
                continue
            sources.append({
                "source": source_name,
                "page": page_label
            })
            context_blocks.append(
                f"[PDF {index}: {source_name}, {page_label}]\n{text[:1800]}"
            )

        return {
            "context": "\n\n".join(context_blocks),
            "sources": sources,
            "chunk_count": self._chunk_count
        }

    def _ensure_index(self):
        fingerprint = self._build_fingerprint()
        if not fingerprint:
            self._fingerprint = fingerprint
            self._chunks = []
            self._vectorizer = None
            self._tfidf_matrix = None
            self._chunk_count = 0
            return

        if self._chunks and fingerprint == self._fingerprint:
            return

        self._build_index()
        self._fingerprint = fingerprint

    def _build_fingerprint(self):
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        pdfs = sorted(self.pdf_dir.glob("*.pdf"))
        return tuple(
            (str(path.resolve()), path.stat().st_size, path.stat().st_mtime_ns)
            for path in pdfs
            if path.is_file()
        )

    def _build_index(self):
        try:
            from langchain_community.document_loaders import PyPDFLoader
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            from sklearn.feature_extraction.text import TfidfVectorizer
        except ImportError as exc:
            raise RuntimeError(
                "PDF RAG dependencies are missing. Install langchain, "
                "langchain-community, langchain-text-splitters, pypdf, and scikit-learn."
            ) from exc

        documents = []
        for pdf_path in sorted(self.pdf_dir.glob("*.pdf")):
            if not pdf_path.is_file():
                continue
            try:
                loader = PyPDFLoader(str(pdf_path))
                documents.extend(loader.load())
            except Exception as exc:
                raise RuntimeError(f"Could not load PDF {pdf_path.name}: {exc}") from exc

        if not documents:
            self._chunks = []
            self._vectorizer = None
            self._tfidf_matrix = None
            self._chunk_count = 0
            return

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1100,
            chunk_overlap=180,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = splitter.split_documents(documents)
        self._chunk_count = len(chunks)
        if not chunks:
            self._chunks = []
            self._vectorizer = None
            self._tfidf_matrix = None
            return

        texts = [
            " ".join((chunk.page_content or "").split())
            for chunk in chunks
        ]
        vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=12000
        )
        self._tfidf_matrix = vectorizer.fit_transform(texts)
        self._vectorizer = vectorizer
        self._chunks = chunks

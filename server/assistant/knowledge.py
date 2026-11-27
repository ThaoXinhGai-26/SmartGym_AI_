import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from providers import get_embedding_provider


SERVER_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = SERVER_DIR / "data"
INDEX_PATH = SERVER_DIR / "assistant" / "assistant_index.sqlite3"
GYM_GUIDE = DATA_DIR / "gymmaster_guide.md"


class KnowledgeIndexNotReady(RuntimeError):
    pass


def _chunks(text: str, size: int = 1500, overlap: int = 220) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    result = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        result.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return result


def collect_documents() -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    if GYM_GUIDE.is_file():
        for number, chunk in enumerate(_chunks(GYM_GUIDE.read_text(encoding="utf-8")), 1):
            documents.append({"source": GYM_GUIDE.name, "page": None, "part": number, "text": chunk})

    # Only source PDFs are indexed. Benchmark and scripts are intentionally excluded.
    for pdf_path in sorted(DATA_DIR.glob("*.pdf")):
        reader = PdfReader(str(pdf_path))
        for page_number, page in enumerate(reader.pages, 1):
            page_text = page.extract_text() or ""
            for part, chunk in enumerate(_chunks(page_text), 1):
                documents.append({
                    "source": pdf_path.name,
                    "page": page_number,
                    "part": part,
                    "text": chunk,
                })
    if not documents:
        raise RuntimeError("Không tìm thấy tài liệu để lập chỉ mục trong server/data.")
    return documents


def build_index() -> dict[str, int]:
    documents = collect_documents()
    provider = get_embedding_provider()
    vectors = []
    batch_size = 32
    for offset in range(0, len(documents), batch_size):
        batch = documents[offset:offset + batch_size]
        vectors.extend(provider.embed_documents([
            (item["source"], item["text"]) for item in batch
        ]))
        completed = min(offset + batch_size, len(documents))
        print(f"Đã nhúng {completed}/{len(documents)} đoạn tài liệu.", flush=True)
    db = sqlite3.connect(INDEX_PATH)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS chunks (id INTEGER PRIMARY KEY, source TEXT NOT NULL, page INTEGER, part INTEGER NOT NULL, text TEXT NOT NULL, embedding TEXT NOT NULL)")
        db.execute("DELETE FROM chunks")
        for item, vector in zip(documents, vectors):
            db.execute(
                "INSERT INTO chunks(source,page,part,text,embedding) VALUES(?,?,?,?,?)",
                (item["source"], item["page"], item["part"], item["text"], json.dumps(vector)),
            )
        db.commit()
    finally:
        db.close()
    return {"chunks": len(documents), "files": len({item["source"] for item in documents})}


def index_status() -> dict[str, Any]:
    if not INDEX_PATH.is_file():
        return {"ready": False, "chunks": 0}
    try:
        db = sqlite3.connect(INDEX_PATH)
        count = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        db.close()
        return {"ready": count > 0, "chunks": count}
    except sqlite3.Error:
        return {"ready": False, "chunks": 0}


def retrieve(query: str, limit: int = 5) -> list[dict[str, Any]]:
    if not index_status()["ready"]:
        raise KnowledgeIndexNotReady(
            "Kho tri thức chưa được lập chỉ mục. Trong thư mục server, chạy "
            "..\\.venv\\Scripts\\python.exe -m assistant.build_index rồi gửi lại câu hỏi."
        )
    query_vector = get_embedding_provider().embed_query(query)
    db = sqlite3.connect(INDEX_PATH)
    try:
        rows = db.execute("SELECT source,page,part,text,embedding FROM chunks").fetchall()
    finally:
        db.close()

    query_terms = set(re.findall(r"[\wÀ-ỹ]+", query.casefold()))
    ranked = []
    for source, page, part, text, vector_json in rows:
        vector = json.loads(vector_json)
        if len(vector) != len(query_vector):
            continue
        similarity = sum(a * b for a, b in zip(query_vector, vector))
        terms = set(re.findall(r"[\wÀ-ỹ]+", text.casefold()))
        lexical = len(query_terms & terms) / max(len(query_terms), 1)
        score = similarity + min(lexical * 0.12, 0.12)
        ranked.append((score, similarity, source, page, part, text))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        {"score": round(score, 4), "similarity": round(similarity, 4),
         "source": source, "page": page, "part": part, "text": text}
        for score, similarity, source, page, part, text in ranked[:limit]
    ]

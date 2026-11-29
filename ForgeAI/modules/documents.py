import io, csv
from pypdf import PdfReader
from docx import Document as DocxDocument

def _decode(data):
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:
            pass
    return data.decode("utf-8", errors="ignore")

def load_documents(uploaded_files):
    docs, errors = [], []
    for f in uploaded_files:
        name = f.name
        raw = f.getvalue()
        ext = name.lower().rsplit(".", 1)[-1]
        try:
            if ext == "pdf":
                reader = PdfReader(io.BytesIO(raw))
                text = "\n".join((p.extract_text() or "") for p in reader.pages)
            elif ext == "docx":
                d = DocxDocument(io.BytesIO(raw))
                text = "\n".join(p.text for p in d.paragraphs)
                for table in d.tables:
                    text += "\n" + "\n".join(" | ".join(c.text for c in row.cells) for row in table.rows)
            elif ext == "csv":
                text = _decode(raw)
                rows = list(csv.reader(io.StringIO(text)))
                text = "\n".join(" | ".join(row) for row in rows)
            else:
                text = _decode(raw)
            text = text.strip()
            if text:
                docs.append({"source": name, "text": text})
            else:
                errors.append(f"{name}: no extractable text (scanned PDFs need OCR first).")
        except Exception as e:
            errors.append(f"{name}: could not read file ({e}).")
    return docs, errors

def chunk_documents(docs, chunk_size=900, overlap=120):
    chunks = []
    for doc in docs:
        text = doc["text"]
        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            piece = text[start:end].strip()
            if piece:
                chunks.append({"source": doc["source"], "text": piece, "chunk_id": len(chunks)})
            if end == len(text):
                break
            start = max(start + 1, end - overlap)
    return chunks

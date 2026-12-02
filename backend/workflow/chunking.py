def chunk_text(text, chunk_size=500, overlap=100):
    """Split text into paragraph-aware chunks with optional trailing overlap."""
    if not text or not text.strip():
        return []

    sections = [s.strip() for s in text.split("\n\n") if s.strip()]
    chunks = []
    current_chunk = ""

    for section in sections:
        if current_chunk and len(current_chunk) + len(section) + 2 > chunk_size:
            chunks.append(current_chunk.strip())
            if overlap > 0 and len(current_chunk) > overlap:
                tail = current_chunk[-overlap:].lstrip()
                current_chunk = f"{tail}\n\n{section}" if tail else section
            else:
                current_chunk = section
        else:
            current_chunk = f"{current_chunk}\n\n{section}" if current_chunk else section

    if current_chunk and current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks
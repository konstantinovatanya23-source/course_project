"""
Ingestion Pipeline: документи → чанки → embeddings → FAISS індекс
Запуск: python ingest.py
"""
import os
import pickle
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from config import settings


def load_documents(data_dir: str) -> list:
    docs = []
    data_path = Path(data_dir)

    if not data_path.exists():
        data_path.mkdir(parents=True)
        print(f"⚠️  Створено директорію {data_dir}/. Додай .md або .txt файли.")
        return docs

    files = list(data_path.glob("**/*.md")) + list(data_path.glob("**/*.txt"))

    if not files:
        print(f"⚠️  Файли не знайдено в {data_dir}/")
        return docs

    for file_path in files:
        print(f"📄 Завантажую: {file_path.name}")
        try:
            loader = TextLoader(str(file_path), encoding="utf-8")
            loaded = loader.load()
            for doc in loaded:
                doc.metadata["source_file"] = file_path.name
            docs.extend(loaded)
            print(f"   ✅ Завантажено")
        except Exception as e:
            print(f"   ❌ Помилка: {e}")

    return docs


def main():
    print("=" * 50)
    print("📚 Nova Bank — Knowledge Base Ingestion")
    print("=" * 50)

    print(f"\n1️⃣  Завантажую документи з '{settings.data_dir}/'...")
    docs = load_documents(settings.data_dir)
    if not docs:
        return
    print(f"   Загалом: {len(docs)} документів")

    print(f"\n2️⃣  Розбиваю на чанки...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ".", " "],
    )
    chunks = splitter.split_documents(docs)
    print(f"   Розбито на {len(chunks)} чанків")

    print(f"\n3️⃣  Завантажую модель embeddings...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    print("   ✅ Готово")

    print(f"\n4️⃣  Створюю FAISS індекс...")
    os.makedirs(settings.index_dir, exist_ok=True)
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(settings.index_dir)

    # Зберігаємо тексти для BM25
    bm25_data = {
        "texts": [c.page_content for c in chunks],
        "metadatas": [c.metadata for c in chunks],
    }
    with open(os.path.join(settings.index_dir, "bm25_data.pkl"), "wb") as f:
        pickle.dump(bm25_data, f)

    print(f"   ✅ Індекс збережено в '{settings.index_dir}/'")
    print("\n🎉 Ingestion завершено! Запускай: python main.py")


if __name__ == "__main__":
    main()

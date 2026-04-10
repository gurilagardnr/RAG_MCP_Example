import os
import time
import hashlib
import argparse
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter, Language
from openai import OpenAI

# --- STATIC CONFIG ---
CHROMA_HOST = "localhost"
CHROMA_PORT = 8005
LM_STUDIO_URL = "http://localhost:1234/v1"
BATCH_SIZE = 10

# Connect to the Docker bridge
client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
ai_client = OpenAI(base_url=LM_STUDIO_URL, api_key="lm-studio")

def get_hash(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def get_embedding(text):
    try:
        # Snowflake-Arctic-Embed-L-v2.0 is 1024 dims
        response = ai_client.embeddings.create(input=[text.replace("\n", " ")], model="local-model")
        return response.data[0].embedding
    except Exception as e:
        print(f"❌ LM Studio Error: {e}")
        return None

def run_ingest(repo_path):
    # --- DYNAMIC COLLECTION SETUP ---
    # Normalize path and get folder name
    absolute_path = os.path.abspath(os.path.expanduser(repo_path))
    repo_name = os.path.basename(absolute_path.rstrip("/"))
    collection_name = f"repo_{repo_name.lower().replace('-', '_')}"

    print(f"🚀 Master Ingest starting on: {repo_name}")
    print(f"📂 Path: {absolute_path}")
    print(f"📦 Collection: {collection_name}")

    # Connect to the specific collection for this repo
    collection = client.get_or_create_collection(name=collection_name, embedding_function=None)

    python_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.PYTHON, chunk_size=1000, chunk_overlap=100
    )

    ids, vectors, docs, metadatas = [], [], [], []
    stats = {"new": 0, "skipped": 0}

    for root, dirs, files in os.walk(absolute_path):
        # Ignore junk folders
        dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', 'outputs', 'input']]

        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, absolute_path)

                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if not content.strip():
                            continue
                        chunks = python_splitter.split_text(content)
                except Exception as e:
                    print(f"⚠️ Could not read {rel_path}: {e}")
                    continue

                for i, chunk in enumerate(chunks):
                    # Unique ID: repo name + path + index prevents collisions
                    chunk_id = f"{repo_name}_{rel_path}_{i}"
                    current_hash = get_hash(chunk)

                    # --- HASH CHECK ---
                    existing = collection.get(ids=[chunk_id], include=['metadatas'])
                    if existing and existing['metadatas']:
                        if existing['metadatas'][0].get('hash') == current_hash:
                            stats["skipped"] += 1
                            continue

                    # --- GET EMBEDDING ---
                    vec = get_embedding(chunk)
                    if vec:
                        ids.append(chunk_id)
                        vectors.append(vec)
                        docs.append(chunk)
                        metadatas.append({
                            "repo_name": repo_name,
                            "file_path": rel_path,
                            "hash": current_hash,
                            "chunk_index": i
                        })
                        stats["new"] += 1

                    # --- BATCH UPSERT ---
                    if len(ids) >= BATCH_SIZE:
                        collection.upsert(
                            ids=ids,
                            embeddings=vectors,
                            documents=docs,
                            metadatas=metadatas
                        )
                        print(f"📦 Indexed Batch: {rel_path} (Total New: {stats['new']})")
                        ids, vectors, docs, metadatas = [], [], [], []
                        time.sleep(0.05)

    # --- FINAL FLUSH ---
    if ids:
        collection.upsert(ids=ids, embeddings=vectors, documents=docs, metadatas=metadatas)
        print("📥 Final batch committed.")

    print(f"\n✨ DONE: {repo_name} | Added: {stats['new']} | Skipped: {stats['skipped']}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a codebase into ChromaDB")
    parser.add_argument("path", help="The local path to the repository folder")
    args = parser.parse_args()

    run_ingest(args.path)

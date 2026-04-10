import chromadb
import requests

# 1. This function sends your query to LM Studio to get the 1024-dim vector
def get_snowflake_embedding(text):
    url = "http://localhost:1234/v1/embeddings"
    # Ensure 'model' matches the exact ID shown in your LM Studio server logs
    payload = {
        "input": text,
        "model": "snowflake-arctic-embed-l-v2.0"
    }
    response = requests.post(url, json=payload)
    response.raise_for_status() # Error out if LM Studio isn't responding
    return response.json()['data'][0]['embedding']

# 2. Connect to your 8005 Docker bridge
client = chromadb.HttpClient(host="localhost", port=8005)
collection = client.get_or_create_collection("source_code")

# 3. Perform the search
query_text = "How does the KSampler handle noise?"
print(f"🔍 Turning '{query_text}' into a 1024-dim vector...")
query_vector = get_snowflake_embedding(query_text)

print("🚀 Querying ChromaDB...")
results = collection.query(
    query_embeddings=[query_vector], # Use the vector, not the text
    n_results=3
)

# 4. Display the code snippets
for i, doc in enumerate(results['documents'][0]):
    metadata = results['metadatas'][0][i]
    print(f"\n--- Result {i+1} (File: {metadata.get('file_path', 'unknown')}) ---")
    print(doc[:500] + "...")

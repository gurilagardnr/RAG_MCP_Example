import requests
import chromadb
from mcp.server.fastmcp import FastMCP

# --- CONFIG ---
CHROMA_HOST = "YOUR_SERVER_IP"
CHROMA_PORT = 8005
LM_STUDIO_URL = "http://YOUR_SERVER_IP:1234/v1"

# Initialize FastMCP
mcp = FastMCP("Code-RAG")

# Lazy Chroma client — initialized on first use so startup never fails
_client = None

def get_client():
    global _client
    if _client is None:
        _client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
    return _client

def get_embedding(text):
    """Bridge to LM Studio for Snowflake Embeddings"""
    response = requests.post(
        f"{LM_STUDIO_URL}/embeddings",
        json={"input": text, "model": "snowflake-arctic-embed-l-v2.0"}
    )
    return response.json()['data'][0]['embedding']

@mcp.tool()
def list_collections() -> str:
    """
    List all available code collections in the RAG database.
    Call this first to see what codebases are available to search.
    """
    try:
        collections = get_client().list_collections()
        names = [c.name for c in collections]
        return "Available collections:\n" + "\n".join(f"  - {n}" for n in names)
    except Exception as e:
        return f"Error listing collections: {str(e)}"

@mcp.tool()
def search_code(query: str, collection_name: str, n_results: int = 3) -> str:
    """
    Search a codebase for specific logic, classes, or functions.
    Use list_collections first to find available collection names.
    """
    try:
        collection = get_client().get_collection(collection_name)
        vector = get_embedding(query)
        results = collection.query(query_embeddings=[vector], n_results=n_results)

        output = []
        for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
            output.append(f"FILE: {meta['file_path']}\nCODE:\n{doc}\n---\n")

        return "\n".join(output)
    except Exception as e:
        return f"Error searching RAG: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="stdio")

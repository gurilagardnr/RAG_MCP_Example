import chromadb

# Connect to your Docker bridge
client = chromadb.HttpClient(host="localhost", port=8005)

try:
    client.delete_collection("source_code")
    print("🗑️ Collection 'source_code' deleted successfully.")
except Exception as e:
    print(f"⚠️ Error (maybe it was already gone?): {e}")

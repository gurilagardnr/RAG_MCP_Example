# Code RAG — Local Codebase Search with ChromaDB + LM Studio

A local Retrieval-Augmented Generation (RAG) system for indexing and semantically searching Python codebases. Uses ChromaDB for vector storage, LM Studio for embeddings, and exposes search tools to Claude via an MCP server.

## What It Does

1. **Ingests** Python source files from a local directory, splits them into chunks, generates embeddings via LM Studio, and stores them in ChromaDB.
2. **Exposes** semantic search over those collections through an MCP (Model Context Protocol) server so Claude can query your codebases directly.

## Components

```
RAG/
  docker-compose.yml   — Runs ChromaDB in Docker (persistent vector store)
  ingest.py            — Walks a repo, embeds Python files, upserts into ChromaDB
  nuke.py              — Deletes a ChromaDB collection (full wipe)
  search_test.py       — Standalone script to manually test a semantic search query

MCP/
  mcp_chroma_server.py — FastMCP server exposing list_collections and search_code tools
  start_server.sh      — Shell wrapper that launches the MCP server (update paths for your setup)
```

## Requirements

- [Docker](https://www.docker.com/) (for ChromaDB)
- [LM Studio](https://lmstudio.ai/) running locally with the **Snowflake Arctic Embed L v2.0** model loaded
- Python 3.12+ with `chromadb`, `langchain-text-splitters`, `openai`, and `mcp[cli]` installed

## Setup

### 1. Start ChromaDB

Edit `RAG/docker-compose.yml` and set the volume path to wherever you want data persisted:

```yaml
- /your/path/to/chroma_data:/data:z
```

Then start the container:

```bash
cd RAG
docker compose up -d
```

### 2. Ingest a Codebase

```bash
cd RAG
python ingest.py /path/to/your/project
```

This creates a ChromaDB collection named `repo_<projectname>` and indexes all `.py` files. Re-running is safe — already-indexed chunks are skipped via hash comparison.

### 3. Configure and Start the MCP Server

Edit `MCP/start_server.sh` and update the paths to point to your virtual environment and script location:

```bash
exec /your/path/to/rag-mcp/.venv/bin/python /your/path/to/rag-mcp/mcp_chroma_server.py 2>> "$LOG"
```

Also update `MCP/mcp_chroma_server.py` to point to your ChromaDB host/port and LM Studio URL if they differ from the defaults.

Register `start_server.sh` as an MCP server in your Claude config to enable codebase search from within a Claude conversation.

### 4. Test Search (Optional)

Edit the query in `RAG/search_test.py` and run it directly to verify ChromaDB and LM Studio are working:

```bash
cd RAG
python search_test.py
```

## MCP Tools

Once the server is running, Claude has access to two tools:

| Tool | Description |
|------|-------------|
| `list_collections` | Lists all indexed codebases available to search |
| `search_code` | Searches a named collection with a natural-language query |

## Notes

- Only `.py` files are currently indexed. Extending to other languages requires adding splitters in `ingest.py`.
- The `nuke.py` script is a quick utility to drop a single collection by name — edit the collection name before running.
- Chunk size and overlap are configurable constants at the top of `ingest.py`.

## Final Word

-Claude only wrote the README.
-Gemini wrote the code.
-100% vibe coded, only tested/used on CachyOS.

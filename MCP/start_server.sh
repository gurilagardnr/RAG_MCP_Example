#!/bin/bash
# Wrapper for rag-mcp that logs stderr to a file for debugging
LOG="/tmp/rag-mcp.log"
echo "[$(date)] Starting rag-mcp server" >> "$LOG"
echo "PYTHONPATH=$PYTHONPATH" >> "$LOG"
echo "VIRTUAL_ENV=$VIRTUAL_ENV" >> "$LOG"
exec /your/path/to/rag-mcp/.venv/bin/python /your/path/to/rag-mcp/mcp_chroma_server.py 2>> "$LOG"

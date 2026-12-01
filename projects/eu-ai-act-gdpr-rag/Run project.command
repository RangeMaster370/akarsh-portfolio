#!/bin/bash
# Double-click to run the EU AI Act / GDPR RAG project on this Mac (needs Ollama).
cd "$(dirname "$0")" || exit 1
LOG="results/run_log.txt"; mkdir -p results
exec > >(tee -a "$LOG") 2>&1
echo "=== run started $(date) ==="
if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed. Install it from https://ollama.com/download, then double-click this file again."; read -r -p "Press Enter to close"; exit 1
fi
if ! curl -s http://localhost:11434/api/version >/dev/null; then
  echo "Starting Ollama..."; open -a Ollama 2>/dev/null || (ollama serve >/dev/null 2>&1 &)
  for i in $(seq 1 30); do curl -s http://localhost:11434/api/version >/dev/null && break; sleep 1; done
fi
ollama --version
ollama list | grep -q "qwen2.5:3b" || ollama pull qwen2.5:3b || exit 1
ollama list | grep -q "nomic-embed-text" || ollama pull nomic-embed-text || exit 1
python3 --version
python3 -m unittest discover -s tests -v || { echo "Tests failed"; read -r -p "Press Enter to close"; exit 1; }
python3 run_all.py fetch || { echo "Fetch or article check failed: see above."; read -r -p "Press Enter to close"; exit 1; }
caffeinate -i python3 run_all.py run --split dev || exit 1
caffeinate -i python3 run_all.py run --split heldout || exit 1
echo "=== run finished $(date) ==="
read -r -p "Done. Tell Claude in the chat, then press Enter to close."

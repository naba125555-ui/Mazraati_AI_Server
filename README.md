# Mazraati AI Server

Independent veterinary inference API. Model weights remain in private object storage. No external AI API is used.

## Development
Python 3.11+. Install requirements.txt. Copy .env.example to .env, configure secrets outside git, and load environment variables securely. Run python download_model.py to verify and provision weights. Run a compatible llama.cpp llama-server on loopback port 8081 with the verified GGUF, alias mazraati-v8.1, context 4096, parallel 1. Run uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1.

## API
GET /health (liveness only).
GET /api/v1/ai/status (engine readiness).
POST /api/v1/ai/chat with X-API-Key and JSON messages array, alternating user/assistant and ending with user. Existing backend owns history and authentication. Never expose the inference engine directly.

## Status
Initial scaffold. Deployment, engine compatibility, context limits, clinical behavior and performance must be tested before production. System prompting alone does not guarantee scope enforcement. Use HTTPS at the deployment boundary. No production secrets or model weights in git.

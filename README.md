# Twiggy Genie
Order food from an AI assistant over MCP, or in Genie, the web chat.

## Setup
    pip install -r requirements.txt
    copy .env.example to .env and fill it in
    uvicorn app.main:app --port 8000
Open http://localhost:8000. Tests: `pytest`. Eval: `python scripts/eval.py http://localhost:8000` (writes EVAL.md).

## MCP
Endpoint `/mcp` (Streamable HTTP), header `Authorization: Bearer <token from POST /auth/login>`. Tokens last 12 hours.

## Deploy
Build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Use Postgres in DATABASE_URL.

## Test logins
Add the account you create on the live site.

## Feature status
Built: registration and login, diet/allergen/price/ETA/spice search, menu, cart, preview and confirm, second check above ₹2000, order status simulator, MCP tools, Genie chat, eval script.
To verify against the full brief: tool names and endpoints.

## AI usage log
Claude helped write the MCP server, API wiring, chat agent, UI, eval script and docs, and edited existing services and routes.

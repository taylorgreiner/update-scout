# UpdateScout - Getting Started (API Only)

## First Milestone: Working REST API

User can interact with UpdateScout entirely through HTTP requests:
```bash
# Start the API
uvicorn src.api.main:app --reload

# Add a monitor
curl -X POST http://localhost:8000/api/monitors \
  -H "Content-Type: application/json" \
  -d '{...}'

# List monitors
curl http://localhost:8000/api/monitors

# View API docs
open http://localhost:8000/docs
```

## No Web UI Required

- FastAPI auto-generates Swagger UI at `/docs`
- Users can test API there or use curl/Postman
- SaaS version will add web UI later

## Build Order

1. ✅ FastAPI app skeleton
2. ✅ SQLite database with SQLAlchemy
3. ✅ Monitor CRUD endpoints
4. ✅ Changes endpoints
5. ✅ Auto-generated API docs
6. ⏭️ Background monitoring (next phase)
```

## Key Benefits of API-Only Approach

1. **Clean separation** - Open source = engine, SaaS = UI/UX
2. **Maximum flexibility** - Users can build their own UIs
3. **Simpler to maintain** - No frontend dependencies/frameworks
4. **Easier to test** - API testing is straightforward
5. **Docker-friendly** - Single container, single port
6. **Integration-ready** - Easy to integrate into other tools

## What to Tell Claude Code
```
"I want to build UpdateScout as a pure REST API - no web frontend. 

Users will interact entirely via HTTP requests (curl, Postman, etc.). 
FastAPI will auto-generate Swagger docs at /docs for testing.

Please read PROJECT_SPEC.md and build:
1. FastAPI application (API only)
2. SQLAlchemy models
3. CRUD endpoints for monitors
4. Changes listing endpoints
5. Ensure OpenAPI/Swagger docs are auto-generated

No HTML templates, no JavaScript, no CSS - pure API."
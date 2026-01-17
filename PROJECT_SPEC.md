# UpdateScout - Universal Release Notes Monitoring (Open Source Core)

## Project Overview
Build a self-hosted, Docker-containerized **REST API** that monitors release notes pages and alerts users when changes match their interests. No web UI - pure API.

## What This IS
- ✅ REST API for managing monitored pages
- ✅ Background job scheduler for checking pages
- ✅ LLM-powered change detection and relevance scoring
- ✅ Email notifications via SMTP
- ✅ Webhook support
- ✅ SQLite database
- ✅ Docker container
- ✅ Fully self-hostable

## What This is NOT
- ❌ No web frontend/UI
- ❌ No user authentication (single-user or trust-based)
- ❌ No user accounts/multi-tenancy
- ❌ No payment processing
- ❌ No fancy dashboards

Users interact via:
- HTTP API calls (curl, Postman, etc.)
- Optional CLI tool for convenience
- Their own custom frontends if they want

### Technology Stack
- **Language**: Python 3.11+
- **Framework**: FastAPI (REST API only)
- **Database**: SQLite
- **LLM**: Provider-agnostic (OpenAI, Anthropic, Ollama)
- **Background Jobs**: APScheduler
- **Container**: Docker + docker-compose
- **NO FRONTEND FRAMEWORKS**

### API Endpoints
```
# Monitored Pages
POST   /api/monitors              # Create new monitored page
GET    /api/monitors              # List all monitors
GET    /api/monitors/{id}         # Get specific monitor
PUT    /api/monitors/{id}         # Update monitor (change interest, etc.)
DELETE /api/monitors/{id}         # Delete monitor
POST   /api/monitors/{id}/check   # Manually trigger check now

# Changes/Results
GET    /api/changes               # List detected changes
GET    /api/changes/{id}          # Get specific change details
PUT    /api/changes/{id}/read     # Mark change as read

# System
GET    /api/health                # Health check
GET    /api/status                # System status (job queue, etc.)
POST   /api/config                # Update system config (SMTP, LLM, etc.)
```

### Example Usage (curl)
```bash
# Add a page to monitor
curl -X POST http://localhost:8000/api/monitors \
  -H "Content-Type: application/json" \
  -d '{
    "user_email": "taylor@ussignal.com",
    "company_name": "Microsoft",
    "product_name": "Intune",
    "url": "https://techcommunity.microsoft.com/t5/intune-customer-success/bg-p/IntuneCustomerSuccess",
    "interest_description": "Any changes affecting CSP partners or pricing",
    "check_frequency": "daily"
  }'

# List all monitors
curl http://localhost:8000/api/monitors

# List detected changes
curl http://localhost:8000/api/changes

# Manually trigger a check
curl -X POST http://localhost:8000/api/monitors/1/check
```

### Docker Usage
```bash
# Run the container
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/data \
  -e OPENAI_API_KEY=sk-... \
  -e SMTP_HOST=smtp.gmail.com \
  -e SMTP_USER=your@email.com \
  -e SMTP_PASSWORD=yourpass \
  updatescout/core:latest

# Or use docker-compose
docker-compose up -d
```

### Optional: Basic CLI Tool

Simple CLI for common operations (built with Python Click or Typer):
```bash
# Using the CLI (optional convenience wrapper)
updatescout add-monitor \
  --url "https://..." \
  --company "Microsoft" \
  --product "Intune" \
  --interest "CSP pricing changes" \
  --email "taylor@ussignal.com"

updatescout list-monitors
updatescout check-now --id 1
updatescout list-changes
```

CLI is just a thin wrapper over the API - not required.

### Configuration (docker-compose.yml example)
```yaml
version: '3.8'

services:
  updatescout:
    image: updatescout/core:latest
    ports:
      - "8000:8000"
    volumes:
      - ./data:/data
    environment:
      # LLM Provider
      - LLM_PROVIDER=openai
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      # - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      # - OLLAMA_BASE_URL=http://ollama:11434
      
      # Email Notifications
      - SMTP_HOST=smtp.gmail.com
      - SMTP_PORT=587
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASSWORD=${SMTP_PASSWORD}
      - FROM_EMAIL=noreply@updatescout.local
      
      # Monitoring Settings
      - DEFAULT_CHECK_FREQUENCY=daily
      - DATABASE_PATH=/data/updatescout.db
    restart: unless-stopped
```

### Project Structure (NO WEB UI)
```
updatescout/
├── src/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── monitors.py      # Monitor CRUD endpoints
│   │   │   ├── changes.py       # Changes endpoints
│   │   │   └── system.py        # Health, status, config
│   │   └── main.py              # FastAPI app
│   ├── core/
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic request/response schemas
│   │   └── database.py          # DB connection
│   ├── fetchers/
│   │   ├── base.py
│   │   ├── html.py
│   │   └── rss.py
│   ├── llm/
│   │   ├── base.py
│   │   ├── openai.py
│   │   ├── anthropic.py
│   │   └── ollama.py
│   ├── monitoring/
│   │   ├── scheduler.py         # APScheduler
│   │   └── checker.py           # Change detection
│   ├── notifications/
│   │   └── email.py             # SMTP notifications
│   └── cli/                     # Optional CLI tool
│       └── main.py
├── tests/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
└── docs/
    └── API.md                    # API documentation
```

### Documentation Focus

Since there's no UI, **excellent API documentation is critical**:
- OpenAPI/Swagger auto-generated from FastAPI
- Clear README with curl examples
- Docker setup instructions
- Configuration reference

### API Response Examples
```json
// POST /api/monitors response
{
  "id": 1,
  "user_email": "taylor@ussignal.com",
  "company_name": "Microsoft",
  "product_name": "Intune",
  "url": "https://...",
  "interest_description": "CSP pricing changes",
  "check_frequency": "daily",
  "last_checked": null,
  "active": true,
  "created_at": "2025-01-16T10:30:00Z"
}

// GET /api/changes response
{
  "changes": [
    {
      "id": 1,
      "monitored_page_id": 1,
      "company_name": "Microsoft",
      "product_name": "Intune",
      "summary": "New CSP pricing model announced for Q2 2025. Tier-based pricing replaces per-user model.",
      "relevance_score": 0.95,
      "url": "https://...",
      "detected_at": "2025-01-16T09:00:00Z",
      "read": false
    }
  ],
  "total": 1
}
```

## Implementation Priority (API-Only)

### Phase 1: Core API
1. FastAPI setup with proper project structure
2. SQLAlchemy models and database
3. CRUD endpoints for monitors
4. Changes listing endpoints
5. OpenAPI docs auto-generation

### Phase 2: Monitoring Engine
6. HTML fetcher
7. Snapshot storage and hash-based change detection
8. APScheduler for background jobs
9. Manual trigger endpoint

### Phase 3: Intelligence
10. LLM abstraction layer
11. OpenAI integration
12. Change analysis and relevance scoring
13. Email notifications

### Phase 4: Production Ready
14. Docker containerization
15. Environment-based configuration
16. Error handling and logging
17. Health check endpoints
18. Optional CLI tool

### Phase 5: Enhanced Support
19. Additional LLM providers (Anthropic, Ollama)
20. RSS feed support
21. Webhook notifications
22. Rate limiting

## Start Here

Please build:
1. FastAPI project structure (API only, no frontend)
2. SQLAlchemy models for the three tables
3. Basic CRUD API for monitored pages
4. Pydantic schemas for request/response validation
5. OpenAPI documentation (auto-generated by FastAPI)
6. Simple health check endpoint

**Focus**: Clean REST API design with excellent documentation. No UI code whatsoever.
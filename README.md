# Deep Agent — Chainlit + LangChain Deep Agents

A conversational AI application with a **Chainlit** chat UI and a **LangChain Deep Agents** backend that provides planning, sub-agent delegation, file operations, and multi-step reasoning.

## Architecture

```
┌─────────────────────────────────────────────────┐
│              Chainlit Server (app.py)            │
│                                                  │
│  ┌──────────────┐    ┌────────────────────────┐  │
│  │  React UI    │◄──►│  FastAPI + Socket.IO   │  │
│  │  (frontend)  │ WS │  (backend)             │  │
│  │              │    │                        │  │
│  │  - Chat      │    │  app.py  ← handlers    │  │
│  │  - Steps     │    │  agent.py ← deep agent │  │
│  │  - Streaming │    │  tools.py ← web search │  │
│  └──────────────┘    │  config.py ← settings  │  │
│                      └───────────┬────────────┘  │
└──────────────────────────────────┼───────────────┘
                                   │ API calls
                                   ▼
                            LLM Provider
                     (Anthropic / OpenAI / etc.)
```

Chainlit serves both the React frontend and the Python backend in a single process. The frontend communicates with the backend over WebSocket (Socket.IO).

## Project Structure

```
chainlit-sota/
├── app.py              # Chainlit handlers (@cl.on_chat_start, @cl.on_message)
├── agent.py            # Deep agent factory (wraps deepagents.create_deep_agent)
├── tools.py            # Custom tools (Tavily web search)
├── config.py           # Environment-based configuration
├── requirements.txt    # Python dependencies
├── pyproject.toml      # Project metadata
├── .env.example        # Environment variable template
├── chainlit.md         # Welcome screen content
├── .chainlit/
│   └── config.toml     # Chainlit UI and feature settings
└── public/             # Static assets (logos, CSS)
```

## Local Development

### Prerequisites

- Python 3.10+
- An Anthropic API key (or OpenAI key if switching models)

### Setup

```bash
# 1. Clone and enter the project
git clone <repo-url> && cd chainlit-sota

# 2. Create a virtual environment
python -m venv .venv && source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY

# 5. Run
chainlit run app.py --watch
```

The app opens at `http://localhost:8000`.

## Configuration

All settings are controlled via environment variables (`.env` file):

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | Yes | — | Anthropic API key for Claude models |
| `OPENAI_API_KEY` | No | — | OpenAI API key (if using OpenAI models) |
| `TAVILY_API_KEY` | No | — | Enables web search tool |
| `DEEP_AGENT_MODEL` | No | `anthropic:claude-sonnet-4-5-20250929` | Model in `provider:model` format |

## Deployment

### Step 1: Provision a Server

Any Linux server (AWS EC2, GCP VM, DigitalOcean droplet, etc.) with:
- Python 3.10+
- At least 1 GB RAM
- Ports 80/443 open

### Step 2: Install the Application

```bash
# On the server
git clone <repo-url> && cd chainlit-sota
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
nano .env  # add your API keys
```

### Step 3: Run with a Process Manager

Use `gunicorn` or `uvicorn` behind a process manager like `systemd`:

```bash
# Install gunicorn (if not already)
pip install gunicorn

# Run Chainlit via uvicorn (Chainlit exposes a FastAPI app)
chainlit run app.py --host 0.0.0.0 --port 8000
```

**systemd service** (`/etc/systemd/system/deepagent.service`):

```ini
[Unit]
Description=Deep Agent Chainlit App
After=network.target

[Service]
User=deploy
WorkingDirectory=/opt/chainlit-sota
EnvironmentFile=/opt/chainlit-sota/.env
ExecStart=/opt/chainlit-sota/.venv/bin/chainlit run app.py --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now deepagent
```

### Step 4: Reverse Proxy with Nginx

Put Nginx in front for HTTPS and WebSocket support:

```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name yourdomain.com;

    ssl_certificate     /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;

        # WebSocket support (required for Socket.IO)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# Get a free SSL certificate
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com

sudo systemctl restart nginx
```

### Step 5: Docker (Alternative)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t deep-agent .
docker run -d --name deep-agent -p 8000:8000 --env-file .env deep-agent
```

## Deployment Summary

| Step | What | Why |
|------|------|-----|
| 1. Server | Provision a Linux VM | Hosts the application |
| 2. Install | Clone repo, install deps, set `.env` | Application code + secrets |
| 3. Process manager | systemd or Docker | Keeps the app running, auto-restart |
| 4. Reverse proxy | Nginx + SSL | HTTPS, WebSocket proxying, domain name |
| 5. DNS | Point your domain to the server IP | Public access |

> **Note:** Chainlit serves both the frontend and backend in one process. There is no separate frontend deployment — a single `chainlit run app.py` serves everything. If you need a split architecture (e.g., separate frontend SPA + REST API backend), that would require replacing Chainlit's built-in React UI with a custom frontend.

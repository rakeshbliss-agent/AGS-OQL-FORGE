# OQL Forge - AI-Powered Learning Objective Generator

A complete FastAPI backend with frontend for generating learning objectives (OQLs) for pharmaceutical training programs.

## 🚀 Quick Deployment

### GitHub Pages (Frontend Only)
1. Upload this repository to GitHub
2. Go to repository Settings → Pages
3. Select "Deploy from a branch" → "main"
4. Your OQL Forge frontend will be live at `https://yourusername.github.io/repository-name`

### Render (Full API + Backend)
1. Upload to GitHub and connect to [Render](https://render.com)
2. Render will auto-detect configuration from `render.yaml`
3. Deploy the complete backend API
4. Your API will be available at `https://your-app.onrender.com`

## 📁 What's Included

```
oql-forge-final/
├── index.html           # Complete OQL Forge frontend
├── render.yaml          # Render deployment config
├── requirements.txt     # Python dependencies
├── runtime.txt         # Python version
├── server/             # FastAPI backend
│   ├── main.py         # Main application
│   ├── models.py       # Data models
│   ├── retriever.py    # Data retrieval
│   ├── composer.py     # OQL composition
│   ├── ranker.py       # Content ranking
│   ├── validators.py   # Input validation
│   ├── logger.py       # Audit logging
│   ├── dynamic_generator.py # AI content generation
│   ├── llm_service.py  # LLM integration
│   ├── db_init.py      # Database initialization
│   ├── run.py          # Server runner
│   ├── oql_forge.db    # SQLite database
│   └── personas_rebalanced.csv
└── data/               # Training datasets
    ├── personas.csv
    ├── offers.csv
    ├── evidence.csv
    ├── playbooks.csv
    └── (expanded versions)
```

## 🎯 Features

- ✅ **Complete Frontend**: Self-contained HTML with Tailwind CSS and Alpine.js
- ✅ **FastAPI Backend**: Production-ready API with automatic documentation
- ✅ **AI Integration**: OpenAI/Anthropic LLM support with template fallback
- ✅ **Database**: SQLite with pre-loaded pharmaceutical training data
- ✅ **Audit Logging**: Complete request/response tracking
- ✅ **Input Validation**: Robust error handling and validation

## 🌐 API Endpoints (When deployed to Render)

- **Health Check**: `GET /health`
- **Generate OQL**: `POST /generate`
- **API Documentation**: `GET /docs`
- **Selection Options**: `GET /selection-options`

## 🔧 Environment Variables (Optional for Render)

Add these in Render's Environment tab for enhanced AI features:

```bash
LLM_PROVIDER=openai
LLM_MODEL=gpt-4-turbo-preview
LLM_MAX_TOKENS=2000
LLM_TEMPERATURE=0.7
LLM_FALLBACK=true
LOG_LEVEL=INFO

# Add your API keys for LLM features (optional)
OPENAI_API_KEY=your_key_here
# OR
ANTHROPIC_API_KEY=your_key_here
```

## 🧪 Testing

### Frontend (GitHub Pages)
- Visit your deployed GitHub Pages URL
- Use the cascading dropdowns to select roles
- Generate OQLs with the interactive interface

### Backend (Render)
```bash
# Health check
curl https://your-app.onrender.com/health

# Generate OQL
curl -X POST https://your-app.onrender.com/generate \
  -H "Content-Type: application/json" \
  -d '{
    "division": "Business",
    "value_chain": "Clinical",
    "persona_type": "Clinical Operations",
    "role_id": "CLIN_OPS_MGR"
  }'
```

## 🛠️ Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
cd server
uvicorn main:app --reload

# Access API docs
open http://localhost:8000/docs

# Open frontend
open index.html
```

## 📞 Support

- **Frontend**: Works immediately with GitHub Pages
- **Backend**: Works immediately on Render (no API keys required)
- **AI Features**: Add OpenAI/Anthropic API keys for enhanced generation

---

**Ready to deploy! 🚀**

# Director IS-CUT Agent Guidelines

## Project Overview
FastAPI Python backend managing multiple LLM endpoints (vLLM, llama.cpp, OpenAI-compatible) for Embedding, Reranking, and Chat/Completion tasks. Supports multi-modal processing (image, video, text) with unified API access. Vue.js 3 frontend with TailwindCSS.

**Key Features:**
- **Endpoint Management**: Create/edit/delete LLM endpoints via web UI, saved to YAML config
- **Multi-Source Support**: vLLM, llama.cpp, OpenAI-compatible endpoints
- **Capabilities**: Embedding, Reranking, Chat/Completion per endpoint
- **Modalities**: text, image, video, combined (auto-detect for unified chat)
- **Health Monitoring**: Automatic endpoint health checks with dashboard visualization
- **Smart Defaults**: Auto-detect source type from URL pattern

## Directory Structure
```
director_iscut/
├── backend/              # FastAPI application
│   ├── main.py          # Application entry point
│   ├── api/             # API endpoints (v1/, health/)
│   │   ├── v1/
│   │   │   ├── chat_endpoint.py      # Unified chat/completion
│   │   │   ├── embedding_endpoint.py # Embedding endpoint
│   │   │   ├── rerank_endpoint.py    # Reranking endpoint
│   │   │   └── health_endpoint.py    # Health checks
│   │   └── __init__.py
│   ├── models/          # Pydantic request/response models
│   │   ├── __init__.py
│   │   ├── request_models.py         # Request schemas
│   │   └── response_models.py        # Response schemas
│   ├── services/        # LLM endpoint management & routing logic
│   │   ├── __init__.py
│   │   ├── llm_router.py             # Core routing logic
│   │   ├── endpoint_manager.py       # Endpoint CRUD operations
│   │   └── modality_handler.py       # Multi-modal processing
│   ├── config/          # AI settings: endpoints, modalities, capabilities
│   │   ├── __init__.py
│   │   ├── llm_endpoints.yaml        # Multi-LLM configuration
│   │   └── loader.py                 # YAML config loader
│   ├── utils/           # Helper functions (modalities, routing)
│   │   ├── __init__.py
│   │   ├── routing.py                # Routing utilities
│   │   └── health_checker.py         # Endpoint health monitoring
│   └── requirements.txt
├── frontend/            # Vue.js application
│   ├── src/
│   │   ├── views/
│   │   │   ├── Dashboard.vue         # Main dashboard with health status
│   │   │   ├── Endpoints.vue         # Endpoint management UI
│   │   │   └── Tasks.vue             # Task history (future)
│   │   ├── components/
│   │   │   ├── EndpointCard.vue      # Display endpoint info
│   │   │   ├── EndpointForm.vue      # Create/edit form
│   │   │   ├── HealthBadge.vue       # Health status indicator
│   │   │   └── ModalitySelector.vue  # Modality checkboxes
│   │   ├── api/
│   │   │   ├── client.js             # Axios instance
│   │   │   └── endpoints.js          # API call wrappers
│   │   ├── main.js
│   │   └── App.vue
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── AGENTS.md           # This file
```

## Build & Development Commands

### Backend (FastAPI)
```bash
# Install dependencies
cd backend && pip install -r requirements.txt

# Run development server with auto-reload
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Run tests
pytest tests/ -v --cov=.

# Run single test file
pytest tests/test_<filename>.py -v

# Run single test function
pytest tests/test_<filename>.py::<test_function_name> -v

# Linting
ruff check .

# Type checking
mypy .

# Format code
ruff format .
```

### Frontend (Vue.js)
```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Run lint
npm run lint

# Run tests
npm run test:unit
```

## Code Style Guidelines

### Python (FastAPI)

#### Imports
- Organize imports: standard library → third-party → local
- Use absolute imports
- Group imports with blank lines between categories

```python
from fastapi import FastAPI, HTTPException, APIRouter
from pydantic import BaseModel, Field
from backend.config.llm_endpoints import LLM_ENDPOINTS
from backend.services.rerank_service import RerankService
```

#### Naming Conventions
- Files: `snake_case` (e.g., `llm_router.py`, `embedding_service.py`)
- Classes: `PascalCase` (e.g., `LLMRouter`, `EmbeddingService`)
- Functions/Methods: `snake_case` (e.g., `route_query_to_endpoint`)
- Variables: `snake_case` (e.g., `endpoint_config`, `available_modalities`)
- Constants: `UPPER_SNAKE_CASE` (e.g., `SUPPORTED_MODALITIES`, `DEFAULT_TIMEOUT`)
- API Endpoints: `snake_case` in routes (e.g., `/api/v1/chat`, `/health/endpoints`)

#### Types
- Use type hints for all function signatures
- Prefer Pydantic models for request/response validation
- Use `Annotated` for complex types

```python
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(..., description="User input message")
    modality: Optional[str] = "text"  # text, image, video, or combined
    endpoint_id: Optional[str] = None  # If specified, use specific endpoint

class EmbeddingResponse(BaseModel):
    embeddings: List[List[float]]
    model_used: str
```

#### Error Handling
- Raise HTTPException for API errors with appropriate status codes
- Use try-except blocks for expected exceptions (network failures, timeout)
- Log errors appropriately with context (endpoint_id, modality)
- Return detailed error messages in development, generic in production

```python
from fastapi import HTTPException, status

try:
    response = await client.post(endpoint.url, json=payload)
except ConnectionError as e:
    logger.error(f"Failed to connect to endpoint {endpoint.id}: {e}")
    raise HTTPException(status_code=503, detail="Endpoint unavailable")
```

#### Configuration Management
- Store LLM endpoints in `backend/config/llm_endpoints.yaml`
- Grouped by source type: vLLM, llama.cpp, OpenAI
- Each endpoint defines: capabilities (embedding/rerank/chat), modalities, URL

```yaml
# backend/config/llm_endpoints.yaml
vllm:
  - id: "vllm-chat-1"
    url: "http://localhost:8000"
    capabilities: ["chat", "embedding"]
    modalities: ["text", "image"]

llama_cpp:
  - id: "llamacpp-rerank"
    url: "http://localhost:8002"
    capabilities: ["reranking"]
    modalities: ["text"]

openai:
  - id: "openai-gpt4"
    url: "https://api.openai.com/v1"
    capabilities: ["chat", "embedding"]
    modalities: ["text"]
```

#### Documentation
- Add docstrings to all public functions/classes
- Use FastAPI's OpenAPI metadata for endpoints
- Document request/response models and error cases

```python
@router.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Unified chat/completion endpoint that routes to appropriate LLM.
    
    - Automatically selects endpoint based on requested modality
    - Falls back to default endpoint if none specified
    - Supports multi-modal inputs (image+video+text combined)
    
    Returns: Generated response from selected LLM
    Raises: HTTPException 400 (invalid modality), 503 (endpoint unavailable)
    """
    pass
```

#### Endpoint Management (Frontend)
- Create/edit/delete endpoints via web UI
- Multi-select checkboxes for capabilities (embedding, rerank, chat)
- Multi-select checkboxes for modalities (text, image, video, combined)
- Auto-detect source type from URL pattern
- YAML config auto-saved on endpoint changes

### Vue.js / JavaScript

#### Imports
- Use absolute imports from `src/`
- Import components, then scripts, then styles

```javascript
import { ref, computed, onMounted } from 'vue'
import api from '@/api/client'
import EndpointCard from '@/components/EndpointCard.vue'
```

#### Naming Conventions
- Components: `PascalCase` (e.g., `EndpointManager.vue`, `ModalSelector.vue`)
- Props/Emits: `camelCase` (e.g., `endpointConfig`, `updateEndpoints`)
- Variables/Functions: `camelCase`
- Constants: `UPPER_SNAKE_CASE`
- CSS Classes: Use Tailwind utility classes

#### Types
- Use TypeScript if possible, otherwise JSDoc comments
- Define prop types explicitly
- Use composition API with `<script setup>`

```javascript
const props = defineProps({
  endpointId: {
    type: String,
    required: true
  },
  capabilities: {
    type: Array,
    default: () => []
  }
})

const selectedModality = ref('text')
```

#### Endpoint Management (Frontend)
- Create/edit/delete endpoints via web UI
- Multi-select checkboxes for capabilities (embedding, rerank, chat)
- Multi-select checkboxes for modalities (text, image, video, combined)
- Auto-detect source type from URL pattern
- YAML config auto-saved on endpoint changes

#### Error Handling
- Handle API errors in service layer (`@/api/client.js`)
- Show user-friendly error messages with retry options
- Log errors for debugging with endpoint context

```javascript
try {
  const response = await api.post('/api/v1/chat', chatRequest)
} catch (error) {
  console.error(`Failed to call ${error.config.url}:`, error)
  errorMessage.value = `Endpoint unavailable: ${error.response?.data?.detail || 'Unknown error'}`
  showRetryButton.value = true
}
```

#### Endpoint Management (Frontend)
- Create/edit/delete endpoints via web UI
- Multi-select checkboxes for capabilities (embedding, rerank, chat)
- Multi-select checkboxes for modalities (text, image, video, combined)
- Auto-detect source type from URL pattern
- YAML config auto-saved on endpoint changes

## TailwindCSS Guidelines

### Utility-First Approach
- Use Tailwind utility classes directly in templates
- Avoid custom CSS when possible
- Combine utilities for complex styling

### Component Styling
```html
<div class="flex flex-col md:flex-row gap-4 p-6 bg-white rounded-lg shadow">
  <div class="flex-1">
    <h3 class="text-lg font-semibold text-gray-900">Endpoint Name</h3>
    <p class="text-sm text-gray-500 mt-1">vLLM | text, image</p>
  </div>
  <button 
    class="px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition">
    Test Endpoint
  </button>
</div>
```

### Responsive Design
```html
<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  <EndpointCard 
    v-for="endpoint in endpoints" 
    :key="endpoint.id"
    :endpoint="endpoint" />
</div>
```

## API Integration

### Backend to Frontend
- Use RESTful conventions (GET, POST, PUT, DELETE)
- Version APIs: `/api/v1/...`
- Return consistent response format:

```json
{
  "data": {
    "response": "...",
    "model_used": "vllm-embed"
  },
  "message": "Success",
  "status": 200
}
```

### Frontend API Service
```javascript
// frontend/src/api/client.js
import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
})

api.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error)
    
    // Handle specific error cases
    if (error.response?.status === 503) {
      console.warn('Endpoint unavailable - may need restart')
    }
    
    return Promise.reject(error)
  }
)

export default api
```

## Testing Guidelines

### Backend Tests
- Place tests in `backend/tests/`
- Use pytest for testing
- Mock external LLM endpoint calls with `pytest-mock`
- Test routing logic, modality handling, error cases
- Aim for >80% coverage

```bash
# Run all tests with coverage
pytest tests/ -v --cov=.

# Test LLM routing
pytest tests/test_llm_router.py::test_route_to_correct_endpoint -v

# Test multi-modal support
pytest tests/test_modalities.py::test_image_text_combined -v
```

### Frontend Tests
- Unit tests for components (EndpointCard, ModalSelector)
- Integration tests for key flows (endpoint management, chat workflow)
- Use Vitest or Jest with Vue Test Utils

## Multi-Modal Processing Guidelines

### Supported Modalities
- `text`: Standard text processing
- `image`: Image embeddings/processing
- `video`: Video frame extraction and processing
- `combined`: Multiple modalities together (e.g., image+text)

### Routing Logic
1. Check request's `modality` field
2. Find endpoints that support requested modality
3. If `endpoint_id` specified, validate it supports the modality
4. Fall back to default endpoint if no match found
5. For combined modalities: route to endpoints supporting ALL modalities

```python
# backend/utils/routing.py
def get_endpoint_for_modality(modality: str, capabilities: List[str]):
    """Find endpoint that supports both requested capability and modality."""
    for endpoint in LLM_ENDPOINTS:
        if (modality in endpoint.modalities and 
            any(cap in endpoint.capabilities for cap in capabilities)):
            return endpoint
    raise HTTPException(status_code=400, detail="No endpoint supports this combination")
```

## CI/CD Pipeline

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: cd backend && pip install -r requirements.txt
      - run: pytest tests/ --cov=.
  
  test-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: cd frontend && npm ci
      - run: npm run lint
      - run: npm run build
```

## Environment Variables

### Backend (.env)
```env
# LLM Endpoint Configuration (can override YAML config)
LLM_ENDPOINTS_FILE=backend/config/llm_endpoints.yaml

# Server Settings
PORT=8000
DEBUG=true
HOST=0.0.0.0

# AI Provider Keys (if needed for authenticated endpoints)
OPENAI_API_KEY=your_openai_key_here

# Logging
LOG_LEVEL=INFO
```

### Frontend (.env)
```env
VITE_API_URL=http://localhost:8000/api/v1
VITE_APP_NAME="Director IS-CUT"
VITE_ENABLE_HEALTH_CHECKS=true
```

## Git Workflow

- Branch naming: `feature/`, `fix/`, `docs/`
- Commit message format: `<type>: <description>`
  - Types: feat, fix, docs, style, refactor, perf, test
- PR reviews required before merge
- Squash commits on merge

## Cursor/Copilot Rules

- Always add type hints to Python functions
- Use composition API in Vue components (`<script setup>`)
- Follow Tailwind utility-first principles
- Write meaningful commit messages
- Test changes before committing
- Keep functions focused and small (<50 lines)
- Document public APIs and complex logic
- **For LLM endpoints**: Always validate modality support before routing
- **Multi-modal**: Test image+text, video+text combinations thoroughly
- **Config files**: Maintain `llm_endpoints.yaml` with clear comments for each endpoint
- **For LLM endpoints**: Always validate modality support before routing
- **Multi-modal**: Test image+text, video+text combinations thoroughly
- **Config files**: Maintain `llm_endpoints.yaml` with clear comments for each endpoint
- **For LLM endpoints**: Always validate modality support before routing
- **Multi-modal**: Test image+text, video+text combinations thoroughly
- **Config files**: Maintain `llm_endpoints.yaml` with clear comments for each endpoint

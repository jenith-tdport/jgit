# CLAUDE.md - AI Assistant Guide for Brain Voice Chat System

> **Last Updated**: 2025-11-22
> **Repository**: jgit/brain
> **Purpose**: Real-time voice-to-voice AI chat with voice cloning capabilities

---

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Repository Structure](#repository-structure)
3. [Technology Stack](#technology-stack)
4. [Architecture & Design Patterns](#architecture--design-patterns)
5. [Development Workflow](#development-workflow)
6. [Key Conventions](#key-conventions)
7. [Important Implementation Details](#important-implementation-details)
8. [Testing & Debugging](#testing--debugging)
9. [Deployment & Startup](#deployment--startup)
10. [Future Plans](#future-plans)
11. [AI Assistant Guidelines](#ai-assistant-guidelines)

---

## 🎯 Project Overview

**Brain** is a real-time streaming voice chat interface that combines:
- **LLM Integration**: Connects to Ollama models (default: `captaineris-nebula:latest`)
- **Voice Input**: Browser-based speech recognition (Web Speech API)
- **Voice Output**: Multiple TTS engines (Kokoro for preset voices, F5-TTS for voice cloning)
- **Voice Cloning**: Advanced F5-TTS integration for custom voice synthesis
- **Streaming Architecture**: Real-time WebSocket communication for instant responses

### Core Features
- 🎤 Voice recording with MediaRecorder API and Voice Activity Detection (VAD)
- 🔊 Dual TTS modes: Kokoro (fast, preset voices) and F5-TTS (voice cloning)
- ⚡ Real-time streaming responses with sentence-level TTS synthesis
- 🧠 Intelligent sentence buffering for natural speech output
- 🎭 Reference audio management for voice cloning
- 📊 Server status monitoring and health checks

### Project Stats
- **Total Size**: 608 KB
- **Code Files**: 21 files (~3,500 lines)
- **Backend**: Python FastAPI (512 lines main.py)
- **Frontend**: Vanilla JavaScript (1,454 lines app.js)
- **Dependencies**: Minimal (5 core Python packages)

---

## 📁 Repository Structure

```
/home/user/jgit/
├── .git/                          # Git repository
├── .gitignore                     # Ignore: venv/, __pycache__, *.log, reference_audio/
├── README.md                      # User-facing documentation
├── CLAUDE.md                      # This file - AI assistant guide
│
├── setup.sh                       # Python venv setup script
├── start_jenith.sh                # Main orchestration script (starts all services)
│
├── requirements_full.txt          # Extended dependency list
├── voice-dependencies.md          # Voice service documentation
├── context_engineering_plan.md    # Future: Context management strategy (DESIGN PHASE)
├── model_ui_structure_plan.md     # Future: Multi-model UI (PLANNED)
├── voice_ui_structure_plan.md     # Future: Enhanced voice UI (PLANNED)
│
├── backend/                       # Python FastAPI Backend
│   ├── main.py                    # ⭐ Core application (WebSocket, REST API, ChatService)
│   ├── f5_tts_client.py           # F5-TTS Gradio integration client
│   ├── tts_manager.py             # Multi-model TTS abstraction layer
│   ├── requirements.txt           # Core dependencies (fastapi, uvicorn, httpx, etc.)
│   │
│   ├── find_port.py               # Utility: Port discovery
│   ├── debug_f5_endpoints.py      # Utility: F5-TTS endpoint debugging
│   ├── probe_gradio.py            # Utility: Gradio API probe
│   ├── get_gradio_info.py         # Utility: Gradio endpoint info
│   ├── find_f5_generate.py        # Utility: F5-TTS endpoint finder
│   │
│   ├── test_*.py                  # 9 F5-TTS test files (various aspects)
│   └── reference_audio/           # 🚫 .gitignore - User-uploaded voice samples
│
└── frontend/                      # Web UI Frontend
    ├── index.html                 # Main HTML structure
    └── static/
        ├── app.js                 # ⭐ BrainChat class (1,454 lines)
        ├── voice-settings.js      # VoiceSettings class (365 lines)
        └── style.css              # Dark theme styling (OpenWebUI-inspired)
```

### Key Entry Points
| File | Purpose | Lines |
|------|---------|-------|
| `backend/main.py` | FastAPI server, WebSocket handler, ChatService, TTS routing | 512 |
| `frontend/index.html` | Main HTML interface with chat and voice UI | - |
| `frontend/static/app.js` | BrainChat controller, MediaRecorder, WebSocket client | 1,454 |
| `start_jenith.sh` | Service orchestration (TTS-WebUI + Brain UI) | 54 |

---

## 🛠 Technology Stack

### Backend Stack
```python
Framework:       FastAPI 0.104.1
Server:          Uvicorn 0.24.0 (with --reload for development)
HTTP Client:     httpx 0.25.2 (async requests)
Real-time:       WebSockets 12.0
LLM Integration: HTTP streaming to Ollama (localhost:11434)
TTS Integration:
  - Gradio Client 1.12.1 (F5-TTS)
  - OpenAI-compatible API (Kokoro)
Python Version:  3.x
```

**Core Dependencies** (`backend/requirements.txt`):
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
httpx==0.25.2
websockets==12.0
python-multipart==0.0.6
```

### Frontend Stack
```javascript
Architecture:    Vanilla JavaScript ES6+ (no build step)
UI Framework:    Custom CSS (dark theme)
APIs:
  - MediaRecorder API     (audio recording)
  - Web Speech API        (speech recognition - Chrome/Edge/Safari)
  - WebSocket             (real-time communication)
  - Fetch API             (HTTP requests)
Audio Handling:  Base64 encoding for WebSocket audio transmission
```

### External Services
```yaml
Ollama:          localhost:11434    # LLM inference (captaineris-nebula:latest)
TTS-WebUI:       localhost:7771     # F5-TTS Gradio interface (voice cloning)
Kokoro Docker:   localhost:8881     # OpenAI-compatible TTS API (preset voices)
Brain UI:        localhost:6061     # Main web interface
```

---

## 🏗 Architecture & Design Patterns

### Backend Architecture

```
FastAPI Application (port 6061)
│
├── Static File Serving
│   └── /frontend → Mounted at root (index.html, /static/*)
│
├── WebSocket Endpoint: /ws
│   ├── Message Type: "chat"             → Stream LLM + TTS
│   ├── Message Type: "tts_test"         → Test TTS only
│   ├── Message Type: "set_f5_reference" → Upload voice sample
│   └── Message Type: "ping"             → Health check
│
├── REST Endpoints
│   ├── GET  /health                     → Service health check
│   ├── GET  /models/ollama              → List available Ollama models
│   ├── POST /api/upload-reference-audio → F5-TTS voice upload
│   ├── POST /api/transcribe             → Whisper transcription
│   └── POST /tts/generate               → Generate TTS audio
│
└── Services
    ├── ChatService                      → Main orchestrator
    │   ├── stream_llm_response()        → Ollama streaming
    │   ├── generate_tts()               → TTS routing (F5/Kokoro)
    │   └── is_sentence_boundary()       → Sentence detection for TTS
    │
    ├── F5TTSClient (f5_tts_client.py)   → Gradio API wrapper
    │   └── call_f5_tts()                → Voice cloning interface
    │
    └── TTSManager (tts_manager.py)      → Multi-model abstraction
```

### Frontend Architecture

```
BrainChat Class (Main Controller)
│
├── Connection Management
│   ├── WebSocket connection to /ws
│   └── Auto-reconnect logic
│
├── Audio Input System
│   ├── MediaRecorder API setup
│   ├── Voice Activity Detection (VAD)
│   │   ├── analyser (Web Audio API)
│   │   ├── Silence detection (-30 dB threshold)
│   │   ├── Hangover time (300ms)
│   │   └── Auto-send on silence
│   └── Manual recording controls
│
├── Audio Output System
│   ├── Audio queue management
│   ├── Base64 decode → Blob → URL
│   ├── Sequential playback
│   └── TTS state tracking (prevents VAD during playback)
│
├── Message Display
│   ├── Welcome screen
│   ├── User messages
│   ├── Assistant streaming text
│   └── Audio status indicators
│
└── Voice Settings Integration
    └── VoiceSettings class (voice-settings.js)
        ├── Model selection (Kokoro/F5-TTS/XTTS/Bark tabs)
        ├── Reference audio upload/recording
        ├── VAD parameter controls
        ├── Voice testing interface
        └── Server status monitoring
```

### Communication Protocol

**WebSocket Message Format** (JSON):

```javascript
// Client → Server
{
  type: "chat",
  message: "User's text input",
  model: "captaineris-nebula:latest",  // LLM model
  voice: "af_aoede",                    // TTS voice ID
  primary_model: "kokoro"               // "kokoro" or "f5-tts"
}

{
  type: "tts_test",
  text: "Test audio",
  voice: "af_aoede",
  model: "kokoro",
  ref_audio: "base64..."                // Optional: F5-TTS reference
}

{
  type: "set_f5_reference",
  ref_audio: "base64...",
  ref_text: "Reference transcript"
}

// Server → Client
{
  type: "text",
  content: "AI response token/sentence"
}

{
  type: "audio",
  data: "base64...",                    // Audio data (WAV/MP3)
  text: "Sentence that was synthesized"
}

{
  type: "done"                          // Stream complete
}

{
  type: "error",
  message: "Error description"
}
```

---

## 🔧 Development Workflow

### Initial Setup

```bash
# 1. Clone repository
cd /home/user/jgit

# 2. Run setup script (creates venv, installs dependencies)
./setup.sh

# 3. Ensure external services are running:
#    - Ollama (localhost:11434)
#    - TTS-WebUI (localhost:7771, 8881)

# 4. Start Brain UI
./start_jenith.sh

# Access at: http://localhost:6061
```

### Development Mode

```bash
# Backend development (auto-reload enabled)
cd /home/user/jgit
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 6061

# Frontend development (no build step - just edit and refresh)
# Edit files in frontend/static/
# Browser refresh loads changes immediately
```

### Configuration

**Main config** in `backend/main.py`:
```python
CONFIG = {
    "ollama_base_url": "http://localhost:11434",        # LLM endpoint
    "tts_webui_base_url": "http://localhost:8881",     # Kokoro TTS
    "default_llm_model": "captaineris-nebula:latest",  # Default LLM
    "default_tts_voice": "af_heart",                    # Default voice
    "default_tts_model": "kokoro"                       # Default TTS engine
}
```

**Port Allocation**:
| Service | Port | Configured In |
|---------|------|---------------|
| Brain UI | 6061 | `start_jenith.sh`, `uvicorn` command |
| F5-TTS Gradio | 7771 | `start_jenith.sh` (GRADIO_SERVER_PORT) |
| Kokoro Docker | 8881 | `start_jenith.sh` (OPENAI_API_PORT) |
| Ollama | 11434 | System default |

---

## 📝 Key Conventions

### Backend Conventions

#### File Naming
- **Snake_case**: `main.py`, `f5_tts_client.py`, `tts_manager.py`
- **Test prefix**: `test_*.py` for all test files
- **Utility suffix**: `debug_*.py` for debugging utilities

#### Code Organization
```python
# main.py structure:
# 1. Imports
# 2. Logging setup
# 3. FastAPI app initialization
# 4. Configuration (CONFIG dict)
# 5. Service classes (ChatService)
# 6. WebSocket endpoint
# 7. REST endpoints
# 8. Static file mounting
```

#### Async/Await Pattern
```python
# ALL I/O operations use async/await
async def stream_llm_response(self, message: str, model: str = None):
    async with self.http_client.stream(...) as response:
        async for chunk in response.aiter_text():
            # Process chunk

# WebSocket handlers
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    async for message in chat_service.stream_llm_response(...):
        await websocket.send_json(message)
```

#### Logging
```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Usage
logger.info("Starting operation...")
logger.error(f"Error occurred: {e}")
logger.warning("Fallback to Kokoro")
```

#### Error Handling
```python
# Graceful fallbacks
try:
    # Try F5-TTS
    audio_data = await call_f5_tts(...)
except Exception as e:
    logger.warning(f"F5-TTS failed: {e}, falling back to Kokoro")
    # Fallback to Kokoro
    audio_data = await kokoro_tts(...)
```

### Frontend Conventions

#### Naming
- **Classes**: PascalCase (`BrainChat`, `VoiceSettings`)
- **HTML IDs**: kebab-case (`voice-btn`, `message-input`, `voice-settings-page`)
- **CSS Classes**: kebab-case with BEM-like structure (`message-container`, `user-message`, `assistant-message`)
- **JavaScript Variables**: camelCase (`audioQueue`, `isRecording`, `vadEnabled`)

#### Class Structure
```javascript
class BrainChat {
    constructor() {
        // 1. Initialize state variables
        this.websocket = null;
        this.isRecording = false;

        // 2. Initialize DOM elements
        this.initializeElements();

        // 3. Setup services
        this.setupMediaRecorder();
        this.setupEventListeners();
        this.connectWebSocket();
    }

    // Public methods
    startRecording() { }
    stopRecording() { }

    // Private/helper methods
    initializeElements() { }
    setupEventListeners() { }
}
```

#### Event Listeners
```javascript
// Centralized event listener setup
setupEventListeners() {
    this.sendBtn?.addEventListener('click', () => this.sendMessage());
    this.voiceBtn?.addEventListener('click', () => this.toggleRecording());
    this.audioToggle?.addEventListener('change', (e) => {
        this.isAudioEnabled = e.target.checked;
    });
}
```

#### WebSocket Message Types
```javascript
// Always use lowercase string types
const messageTypes = {
    CHAT: 'chat',
    TTS_TEST: 'tts_test',
    SET_F5_REFERENCE: 'set_f5_reference',
    PING: 'ping'
};
```

---

## 🔍 Important Implementation Details

### 1. Sentence Buffering for TTS

**Problem**: Streaming LLM outputs tokens continuously, but TTS needs complete sentences.

**Solution**: Buffer tokens until sentence boundary detected.

```python
# backend/main.py - ChatService.stream_llm_response()
def is_sentence_boundary(self, text: str) -> bool:
    """Check if text ends with sentence boundary"""
    return bool(re.search(r'[.!?]\s*$', text.strip()))

# In streaming loop:
buffer = ""
async for chunk in response.aiter_text():
    token = data["response"]
    buffer += token

    if self.is_sentence_boundary(buffer):
        # Send complete sentence to TTS
        yield {"type": "sentence", "text": buffer.strip()}
        buffer = ""
    else:
        # Send token for display only
        yield {"type": "token", "text": token}
```

### 2. Voice Activity Detection (VAD)

**Fixed Parameters** (tuned to prevent false triggers):
```javascript
// frontend/static/app.js - BrainChat constructor
this.silenceThreshold = -30;     // Raised from -45 to -30 (less sensitive)
this.hangoverTime = 300;          // 300ms hangover prevents word cutoff
this.minRecordingTime = 800;      // 800ms minimum prevents rapid cycling
this.restartDelay = 500;          // 500ms cooldown debounce
```

**How it works**:
1. AudioContext analyser monitors microphone level in real-time
2. When level > -30 dB: "Speech detected"
3. When level < -30 dB: Start hangover timer (300ms)
4. If still silent after 300ms AND recording > 800ms: Auto-send
5. Cooldown period (500ms) prevents immediate restart

**TTS Interaction**:
```javascript
// Disable VAD during TTS playback to prevent acoustic feedback
this.audioPlayer.addEventListener('play', () => {
    this.ttsPlaying = true;
    this.stopVoiceDetection();
});

this.audioPlayer.addEventListener('ended', () => {
    this.ttsPlaying = false;
    // Resume VAD after 1 second
    setTimeout(() => this.startVoiceDetection(), 1000);
});
```

### 3. F5-TTS Voice Cloning

**Reference Audio Management**:
```python
# backend/main.py - Upload endpoint
@app.post("/api/upload-reference-audio")
async def upload_reference_audio(file: UploadFile = File(...)):
    # Save to backend/reference_audio/
    file_path = f"backend/reference_audio/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())
    return {"filename": file.filename, "path": file_path}
```

**Gradio Client Integration**:
```python
# backend/f5_tts_client.py
from gradio_client import Client

async def call_f5_tts(text, ref_audio_path, ref_text, gen_text=None):
    client = Client("http://127.0.0.1:7771/")

    result = client.predict(
        ref_audio=handle_file(ref_audio_path),
        ref_text=ref_text,
        gen_text=gen_text or text,
        # ... other params
        api_name="/basic_tts"
    )

    # Result is path to generated audio file
    return result
```

### 4. Audio Queue Management

**Problem**: Multiple audio chunks arrive while previous audio is playing.

**Solution**: Queue-based sequential playback.

```javascript
// frontend/static/app.js
this.audioQueue = [];

async handleAudioData(audioData) {
    this.audioQueue.push(audioData);

    if (!this.audioPlayer.paused) {
        // Currently playing, queue will be processed on 'ended' event
        return;
    }

    // Start playback
    this.playNextAudio();
}

playNextAudio() {
    if (this.audioQueue.length === 0) return;

    const audioData = this.audioQueue.shift();
    const audioBlob = this.base64ToBlob(audioData, 'audio/wav');
    const audioUrl = URL.createObjectURL(audioBlob);

    this.audioPlayer.src = audioUrl;
    this.audioPlayer.play();
}

// Event listener
this.audioPlayer.addEventListener('ended', () => {
    this.playNextAudio(); // Process next in queue
});
```

### 5. Model Fallback Strategy

**Fallback Chain**: F5-TTS → Kokoro

```python
# backend/main.py - ChatService.generate_tts()
if model == "f5-tts":
    try:
        # Attempt F5-TTS voice cloning
        audio_data = await call_f5_tts(...)
        return audio_data
    except Exception as e:
        logger.warning(f"F5-TTS failed: {e}, falling back to Kokoro")
        model = "kokoro"  # Fallback
        voice = CONFIG["default_tts_voice"]

# Kokoro TTS (OpenAI-compatible API)
response = await self.http_client.post(
    f"{CONFIG['tts_webui_base_url']}/v1/audio/speech",
    json={"model": "kokoro", "voice": voice, "input": text}
)
```

---

## 🧪 Testing & Debugging

### Test Files (9 F5-TTS tests)

| Test File | Purpose |
|-----------|---------|
| `test_f5_minimal.py` | Minimal connectivity test |
| `test_f5_connection.py` | Connection verification |
| `test_f5_detailed.py` | Detailed endpoint debugging |
| `test_comprehensive_f5.py` | Full system test |
| `test_f5_direct.py` | Direct model testing |
| `test_f5_file_handle.py` | File handling verification |
| `test_f5_model.py` | Model status test |
| (2 more variations) | Various edge cases |

### Debugging Utilities

```bash
# Port discovery
python backend/find_port.py

# List Gradio endpoints
python backend/debug_f5_endpoints.py

# Probe Gradio API
python backend/probe_gradio.py

# Get endpoint info
python backend/get_gradio_info.py

# Find F5-TTS generate endpoint
python backend/find_f5_generate.py
```

### Common Issues & Solutions

#### Issue: F5-TTS not working
```bash
# 1. Check if TTS-WebUI is running on port 7771
curl http://localhost:7771

# 2. Check Gradio endpoints
python backend/debug_f5_endpoints.py

# 3. Test F5-TTS directly
python backend/test_f5_minimal.py

# 4. Check logs
# Look for "F5-TTS failed" warnings → should fallback to Kokoro
```

#### Issue: No audio output
```javascript
// Check browser console:
// 1. Is audioToggle enabled? (check this.isAudioEnabled)
// 2. Is WebSocket receiving audio data? (look for type: "audio")
// 3. Is audio queue processing? (check this.audioQueue length)
// 4. Browser autoplay policy? (user must interact with page first)
```

#### Issue: VAD too sensitive / not sensitive enough
```javascript
// Adjust in frontend/static/app.js:
this.silenceThreshold = -30;  // Lower = more sensitive (-45), Higher = less sensitive (-20)
this.hangoverTime = 300;      // Increase to prevent word cutoff
this.minRecordingTime = 800;  // Increase to prevent short bursts
```

---

## 🚀 Deployment & Startup

### Production Startup (start_jenith.sh)

```bash
#!/bin/bash

# 1. Clean up stuck processes
pkill -f "port 3031" 2>/dev/null
pkill -f "port 7771" 2>/dev/null

# 2. Start TTS-WebUI (from /jrun)
cd /home/jenith/jrun/TTS-WebUI
source installer_files/env/bin/activate
GRADIO_SERVER_PORT=7771 OPENAI_API_PORT=8881 \
    python server.py --share-gradio --gradio-port 7771 --openai-api-port 8881 &
TTS_PID=$!

# 3. Wait for TTS-WebUI initialization
sleep 15

# 4. Start Brain UI
cd /home/jenith/jgit/brain
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 6061 &
BRAIN_PID=$!

# Services accessible at:
# http://localhost:6061  - Brain UI
# http://localhost:7771  - TTS Gradio
# http://localhost:8881  - Kokoro API
```

### Service Dependencies

**Required**:
- Ollama (localhost:11434) with `captaineris-nebula:latest` model
- TTS-WebUI (localhost:7771, 8881) with Kokoro and F5-TTS

**Optional**:
- F5-TTS (if unavailable, falls back to Kokoro)

### Health Checks

```bash
# Check Brain UI
curl http://localhost:6061/health

# Check Ollama
curl http://localhost:11434/api/tags

# Check Kokoro TTS
curl http://localhost:8881/v1/models

# Check F5-TTS Gradio
curl http://localhost:7771
```

---

## 🔮 Future Plans

### Context Engineering System (DESIGN PHASE)
See `context_engineering_plan.md` for comprehensive details.

**Vision**: Multi-layered context management system that adapts to different models and maintains conversation coherence.

**Key Features** (planned):
- Model-adaptive context (different strategies for different LLMs)
- Hierarchical context layers (System → Memory → Task → Domain)
- Dynamic context windows (optimize for model capabilities)
- Conversation memory persistence
- Model switch continuity
- Context quality metrics

**Implementation Phases**:
1. **Phase 1**: Foundation (basic ContextManager, conversation memory, templates)
2. **Phase 2**: Intelligence (task detection, relevance scoring, optimization)
3. **Phase 3**: Persistence (memory storage, long-term memory, user profiles)
4. **Phase 4**: Optimization (semantic search, effectiveness learning, debugging)

**Impact**: Enables seamless switching between Ollama, NIM, and cloud API models while maintaining context quality.

### Model UI Enhancement (PLANNED)
See `model_ui_structure_plan.md`.

**Vision**: Extended model selection UI supporting multiple providers.

**Planned Providers**:
- Ollama (local models)
- NIM (optimized inference)
- HuggingFace (API access)
- OpenAI, Anthropic, Google (cloud APIs)

### Voice UI Enhancement (PLANNED)
See `voice_ui_structure_plan.md`.

**Vision**: Advanced voice interface with enhanced controls.

**Planned Features**:
- XTTS voice cloning support
- Bark TTS integration
- Enhanced VAD controls (user-adjustable)
- Voice profile management
- Multi-voice conversations

---

## 🤖 AI Assistant Guidelines

### When Working with This Codebase

#### ✅ DO:

1. **Read First, Edit Second**
   - Always read `backend/main.py` and `frontend/static/app.js` before making changes
   - Understand the WebSocket protocol (`type: "chat"`, `"tts_test"`, etc.)
   - Check CONFIG dictionary for service URLs

2. **Respect the Architecture**
   - Backend handles LLM streaming, TTS routing, and state management
   - Frontend handles UI, audio recording, VAD, and playback
   - WebSocket is the communication bridge (not REST for chat)

3. **Follow Conventions**
   - Backend: snake_case, async/await, logging, graceful fallbacks
   - Frontend: camelCase, class-based, event-driven, queue-based audio
   - WebSocket messages: lowercase type strings

4. **Test Changes**
   - Backend: Use `uvicorn --reload` for auto-reload
   - Frontend: Refresh browser (no build step)
   - F5-TTS: Use test files in `backend/test_*.py`

5. **Handle Errors Gracefully**
   - F5-TTS failures should fallback to Kokoro
   - WebSocket disconnects should auto-reconnect
   - Missing services should log warnings, not crash

6. **Preserve Critical Features**
   - Sentence buffering for natural TTS
   - VAD parameters (carefully tuned)
   - Audio queue for sequential playback
   - TTS state tracking (prevents acoustic feedback)

#### ❌ DON'T:

1. **Don't Break the Protocol**
   - WebSocket message types must match both client and server
   - Don't change JSON structure without updating both sides
   - Don't remove fallback mechanisms

2. **Don't Ignore External Dependencies**
   - Changes that require Ollama/TTS-WebUI modifications should be noted
   - Port changes must be updated in CONFIG and start_jenith.sh
   - Don't assume services are always available

3. **Don't Add Unnecessary Complexity**
   - Keep it simple: no build steps, no heavy frameworks
   - Avoid adding dependencies unless critical
   - Don't over-engineer: 3,500 lines is intentionally minimal

4. **Don't Modify VAD Without Testing**
   - VAD parameters are carefully tuned to prevent false triggers
   - Changes can cause rapid cycling or missed speech
   - Test extensively with real voice input

5. **Don't Remove Planning Documents**
   - `context_engineering_plan.md` documents future architecture
   - `model_ui_structure_plan.md` and `voice_ui_structure_plan.md` are roadmaps
   - These inform design decisions

#### 🔍 Common Tasks

##### Adding a New TTS Model
1. Update `backend/tts_manager.py` with new model integration
2. Add fallback logic in `ChatService.generate_tts()`
3. Update `frontend/static/voice-settings.js` with new tab/options
4. Test with `tts_test` WebSocket message type
5. Document configuration in this file

##### Modifying WebSocket Messages
1. Update message type handling in `backend/main.py` (websocket_endpoint)
2. Update message sending in `frontend/static/app.js` (BrainChat class)
3. Ensure both client and server handle new fields
4. Test with browser dev console (WebSocket inspector)

##### Debugging F5-TTS Issues
1. Run `python backend/debug_f5_endpoints.py` to list available endpoints
2. Use `python backend/test_f5_minimal.py` for basic connectivity
3. Check logs for "F5-TTS failed" warnings
4. Verify Gradio is running on port 7771
5. Confirm reference audio files exist in `backend/reference_audio/`

##### Adjusting Voice Activity Detection
1. Open `frontend/static/app.js`
2. Locate BrainChat constructor VAD settings
3. Adjust parameters:
   - `silenceThreshold`: -30 (baseline), lower = more sensitive
   - `hangoverTime`: 300ms (prevents word cutoff)
   - `minRecordingTime`: 800ms (prevents short bursts)
4. Test with real voice input (not synthetic audio)
5. Document changes if they improve reliability

##### Adding LLM Model Support
1. Ensure model is available in Ollama: `ollama list`
2. Model will auto-appear in UI dropdown (fetched from `/models/ollama`)
3. Optionally update `CONFIG["default_llm_model"]` in `backend/main.py`
4. No code changes required (architecture is model-agnostic)

#### 📚 Key Files to Reference

| Task | Read These Files |
|------|------------------|
| WebSocket protocol | `backend/main.py:websocket_endpoint()`, `frontend/static/app.js:connectWebSocket()` |
| TTS routing | `backend/main.py:ChatService.generate_tts()`, `backend/tts_manager.py` |
| Voice recording | `frontend/static/app.js:setupMediaRecorder()`, `startRecording()` |
| VAD logic | `frontend/static/app.js:startVoiceDetection()`, `checkAudioLevel()` |
| F5-TTS integration | `backend/f5_tts_client.py`, `backend/test_f5_*.py` |
| Audio playback | `frontend/static/app.js:handleAudioData()`, `playNextAudio()` |
| Voice settings UI | `frontend/static/voice-settings.js` |
| Service startup | `start_jenith.sh` |

#### 🎯 Design Principles

1. **Simplicity**: Minimal dependencies, no build steps, vanilla JS
2. **Streaming**: Real-time text and audio, no buffering delays
3. **Fallbacks**: Graceful degradation when services unavailable
4. **Modularity**: Clean separation of backend/frontend, clear protocols
5. **Extensibility**: Easy to add new models/voices without major refactoring

#### 🚨 Critical Sections (Modify with Care)

- **Sentence buffering logic** (`backend/main.py:stream_llm_response()`)
  → Ensures natural TTS, don't break regex pattern

- **VAD parameters** (`frontend/static/app.js` constructor)
  → Carefully tuned, changes affect user experience

- **Audio queue processing** (`frontend/static/app.js:playNextAudio()`)
  → Sequential playback, don't introduce race conditions

- **WebSocket message types** (both `backend/main.py` and `frontend/static/app.js`)
  → Protocol must match exactly on both sides

- **F5-TTS fallback** (`backend/main.py:generate_tts()`)
  → Users expect audio output even if F5-TTS fails

---

## 📞 Support & Resources

### Documentation Files
- `README.md` - User-facing quick start guide
- `CLAUDE.md` - This file (AI assistant reference)
- `context_engineering_plan.md` - Future context management architecture
- `model_ui_structure_plan.md` - Future multi-model UI design
- `voice_ui_structure_plan.md` - Future voice enhancements
- `voice-dependencies.md` - Voice service documentation

### External Dependencies Documentation
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Ollama API Docs](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [Gradio Client Docs](https://www.gradio.app/docs/client)
- [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API)
- [MediaRecorder API](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder)

### Current Git Branch
```
Branch: claude/claude-md-mi9sg0rax94pnh36-01D7MrMvk91dJgp273YE1Vzs
Remote: http://local_proxy@127.0.0.1:23326/git/jenith-tdport/jgit
Status: Clean working tree
```

### Recent Commits
- `6c07605` - Fix README ports and remove old startup scripts
- `7d2b0f5` - Initial commit - Brain + F5-TTS system with portable jgit/jrun architecture

---

## 🏁 Quick Reference

### Start the System
```bash
cd /home/user/jgit
./start_jenith.sh
# Access: http://localhost:6061
```

### Development Mode
```bash
# Backend (auto-reload)
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 6061

# Frontend (edit and refresh)
# Edit frontend/static/*.js, *.css, *.html → Refresh browser
```

### Test F5-TTS
```bash
python backend/test_f5_minimal.py
```

### Check Services
```bash
curl http://localhost:6061/health   # Brain UI
curl http://localhost:11434/api/tags # Ollama
curl http://localhost:7771           # F5-TTS Gradio
curl http://localhost:8881/v1/models # Kokoro TTS
```

### Logs
```bash
# Backend logs (if running in terminal)
# Look for: logger.info(), logger.error(), logger.warning()

# Browser console (frontend logs)
# Look for: console.log(), console.error(), WebSocket messages
```

---

**Last Updated**: 2025-11-22
**Maintainer**: AI Assistant (Claude Code)
**Version**: 1.0.0
**Status**: Production-ready, future enhancements planned

For questions or updates, refer to the planning documents or modify this file with new findings.

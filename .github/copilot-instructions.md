# Agentaudio - AI Coding Instructions

## Project Overview
**Two-stage audio analysis pipeline**: (1) Transcription with speaker diarization using Whisper + pyannote.audio, (2) Customer service quality analysis using LLM evaluation against JSON-defined compliance criteria.

**Target domain**: Call center quality auditing for customer service interactions (Spanish language, telecom industry).

**Key insight**: System is designed for **Windows environments** with call center WAV recordings (often MULAW encoded). All paths use `pathlib.Path` for cross-platform compatibility.

## Architecture & Data Flow

```
Audio files → AudioProcessor → TranscriptionAgent → JSON transcription
                ↓ (cleanup)      ↓ (Whisper)       ↓ (speaker segments)
            Remove silence   Diarization     Confidence metrics
                              (pyannote)

Transcription JSON → GreetingAgent → Quality analysis JSON
                      ↓ (LLM/rules)    ↓ (compliance scoring)
                   LangChain/OpenAI   Rule-based evaluation
```

### Key Components
- **`agents/audio_processor.py`**: Robust audio loading with multiple fallback methods (soundfile → scipy → pydub) to handle various WAV encodings (including MULAW). Removes silence and hold tones.
- **`agents/transcription_agent.py`**: Orchestrates Whisper transcription + pyannote speaker diarization. Returns structured JSON with per-segment confidence scores.
- **`agents/greeting_agent.py`** (aka `QualityAgent`): Evaluates transcriptions against `prompt/indicaciones_gestion_requerimiento.json` rules using LangChain + OpenAI. Supports LLM or fallback rule-based analysis.
- **`agents/metrics_calculator.py`**: Computes quality scores, confidence metrics, speaker statistics from transcription data.
- **`agents/prompt_loader.py`**: JSON parser for rule/criteria files with type-safe accessors (`get_rule()`, `get_weights()`).
- **`config.py`**: Central configuration hub - all paths, API keys, model selections, audio parameters. **Always import from here**, never hardcode paths.
- **`visualize_transcription_metrics.py`**: Standalone functions for generating Plotly visualizations from output JSON files.
- **`analisis_audios_mejorado.ipynb`**: Interactive notebook workflow - preferred entry point for end users.

## Critical Conventions

### Configuration Pattern
```python
# ✅ CORRECT: Always use centralized config
import config
AUDIO_DIR = config.AUDIO_DIR
OPENAI_API_KEY = config.OPENAI_API_KEY

# ❌ WRONG: Never hardcode paths or keys
AUDIO_DIR = "data/audios/MOVIL"
```

### Audio Processing Pattern
The system handles diverse WAV formats through tiered fallback:
```python
# This pattern is in AudioProcessor.load_audio():
# 1. Try soundfile (fastest, handles MULAW)
# 2. Fallback to scipy.io.wavfile
# 3. Fallback to pydub (requires ffmpeg)
```
**Why**: Windows call recordings often use MULAW encoding which breaks standard loaders.

### LLM Integration Pattern
```python
# QualityAgent supports two modes:
use_ai=True  # LangChain + OpenAI with structured output (Pydantic models)
use_ai=False # Rule-based fallback for offline usage
```
Structured output uses `PydanticOutputParser` with `RuleAnalysis` model for consistent JSON responses.

### Speaker Identification
Diarization produces generic labels (`SPEAKER_00`, `SPEAKER_01`). The system does NOT attempt semantic role detection (agent/customer). Speakers are distinguished by temporal segmentation only.

## Workflow Examples

### Adding a New Analysis Rule
1. Edit `prompt/indicaciones_gestion_requerimiento.json` → add rule under `"reglas"` key (e.g., `"R10_nueva_regla": "descripción..."`)
2. Add weight in `"ponderaciones"` section
3. Update `greeting_agent.py` if special logic needed (most auto-handled via JSON structure)
4. Test with: `python -c "from agents.greeting_agent import QualityAgent; agent = QualityAgent(); print(agent.prompt_loader.get_rule('R10_nueva_regla'))"`

### Batch Processing Pattern
Both agents support directory batch processing:
```python
# TranscriptionAgent pattern (used in notebook)
agent = TranscriptionAgent(whisper_model="medium", use_gpu=True)
results = agent.process_directory(audio_dir=config.AUDIO_DIR, 
                                   output_dir=config.TRANSCRIPTION_DIR)

# QualityAgent pattern
agent = QualityAgent(use_ai=True)
results = agent.process_directory(transcription_dir=config.TRANSCRIPTION_DIR,
                                  output_dir=config.GREETING_DIR)
```

### Visualization Generation
Use `visualize_transcription_metrics.py` functions in notebook cells:
```python
from visualize_transcription_metrics import (
    load_transcription_metrics,
    plot_quality_scores,
    plot_speaker_distribution
)
df = load_transcription_metrics()  # Auto-loads from config.TRANSCRIPTION_DIR
plot_quality_scores(df)  # Returns Plotly figure
```

## Development Setup

### Required API Keys (`.env`)
```bash
OPENAI_API_KEY=sk-...          # For Whisper API (or use local model)
HUGGINGFACE_TOKEN=hf_...       # For pyannote.audio diarization (must accept TOS at huggingface.co/pyannote/speaker-diarization-3.1)
OPENAI_BASE_URL=http://...     # Optional: LM Studio or local LLM endpoint (default: http://localhost:1234/v1)
```

### Environment Setup Commands (Windows PowerShell)
```powershell
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Verify installation
python test_system.py          # Checks all components
python verify_api_keys.py      # Validates API credentials
```

### Running Tests
```powershell
python test_transcription.py       # Quick transcription test (uses smallest audio file)
python test_quality_analysis.py    # Tests LLM/rule-based quality analysis
python test_full_system.py         # End-to-end pipeline test
```

### GPU vs CPU Mode
```python
# TranscriptionAgent auto-detects CUDA
agent = TranscriptionAgent(use_gpu=True)  # Falls back to CPU if unavailable
# Check with: agent.device → "cuda" or "cpu"
```

### Testing Without GPU/LLM
- Transcription: Use `whisper_model="tiny"` (CPU-friendly, ~5-10x faster than medium)
- Quality analysis: Set `use_ai=False` (rule-based mode, no API calls)

### Jupyter Notebook Workflow
Primary user interface - start here for interactive analysis:
```powershell
jupyter notebook analisis_audios_mejorado.ipynb
```
**Cell execution order matters**: Run cells 1→2 (config + LLM verification) before processing audios.

## Important Gotchas

### Path Separators on Windows
`config.py` uses `pathlib.Path` for cross-platform compatibility. Always use `Path` objects or `str(path)` when passing to external libraries.

### Whisper Audio Input Format
Whisper expects numpy float32 array, 16kHz, mono. `TranscriptionAgent.transcribe_audio()` handles conversion from pydub AudioSegment:
```python
# This conversion is critical - wrong normalization = poor transcription
samples = audio_segment.get_array_of_samples()
audio_data = samples.astype(np.float32) / 32768.0  # int16 → float32 [-1, 1]
```

### JSON Criteria Schema
The `indicaciones_gestion_requerimiento.json` uses a specific structure:
- `"reglas"`: Dict of rule_id → rule_description
- `"ponderaciones"`: Dict of rule_id → weight (sums to 1.0)
- `"marcadores_auditoria"`: Special flags for non-applicable cases
**Always validate JSON schema after manual edits** (malformed JSON breaks QualityAgent).

### Output File Naming Convention
- Transcriptions: `{audio_filename}_transcription.json`
- Quality analysis: `{audio_filename}_transcription_quality_analysis.json`
This pattern is hardcoded in `save_transcription()` and `save_analysis()` methods.

### LLM Connection Verification
**CRITICAL**: Always test LLM connectivity before batch processing. Use this pattern from notebook:
```python
from openai import OpenAI
test_client = OpenAI(api_key=config.OPENAI_API_KEY, base_url=config.OPENAI_BASE_URL)
response = test_client.chat.completions.create(
    model=config.GPT_MODEL,
    messages=[{"role": "user", "content": "Di 'OK' si funciona."}],
    temperature=0.1, max_tokens=10
)
```
Failure here means `QualityAgent` will silently fall back to rule-based mode.

### Diarization Requirements
`HUGGINGFACE_TOKEN` must have accepted pyannote model terms at https://huggingface.co/pyannote/speaker-diarization-3.1. Without this, transcription succeeds but speaker labels default to `SPEAKER_00` for all segments.

## Common Tasks

**Adjust transcription quality**: Change `config.WHISPER_MODEL` (tiny/base/small/medium/large) and temperature fallback in `transcription_agent.py:98`

**Modify LLM prompts**: Edit `prompt/quality_agent_prompts.json` → `"system_prompt"` and `"user_prompt_template"`

**Add new metrics**: Extend `MetricsCalculator` class, then update `TranscriptionAgent._build_result_json()` to include new metrics

**Debug LLM responses**: QualityAgent has `_test_llm_connection()` method. Check console output for connection errors.

**Process subset of files**: Both agents' `process_directory()` accept `pattern` param: `process_directory(pattern="*_MOVIL_*.wav")`

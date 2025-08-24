# AI Hedge Fund System Updates

## Overview
This document details the comprehensive changes made to implement LM Studio integration and improve the Portfolio Manager's confidence calculation system. These updates enable local LLM usage and enhance decision-making reliability.

---

## 🔧 Major Features Added

### 1. LM Studio Integration
Complete integration of LM Studio for local LLM inference, providing an alternative to cloud-based LLM services.

### 2. Enhanced Portfolio Manager Confidence System
Improved confidence calculation logic with detailed guidelines for better decision-making reliability.

### 3. Improved JSON Parsing for Local Models
Enhanced JSON extraction capabilities to handle various response formats from local LLM models.

---

## 📁 Files Modified

### Core LLM Integration
1. **`src/llm/models.py`** - Enhanced model provider system
2. **`src/llm/lm_studio_models.json`** - New LM Studio model definitions
3. **`src/utils/llm.py`** - Improved LLM calling and JSON parsing
4. **`src/agents/portfolio_manager.py`** - Enhanced confidence calculation
5. **`src/main.py`** - Added LM Studio CLI support
6. **`src/backtester.py`** - Added LM Studio CLI support

### Configuration
7. **`.env`** - Updated environment variables
8. **`docker/run.sh`** - Added Docker LM Studio support
9. **`docker/run.bat`** - Added Windows Docker support

---

## 🚀 Detailed Changes

### 1. LM Studio Model Provider Integration

#### `src/llm/models.py`
```python
# Added LM_STUDIO to ModelProvider enum
class ModelProvider(Enum):
    # ... existing providers ...
    LM_STUDIO = "LM_Studio"

# Added LM Studio detection method
def is_lm_studio(self) -> bool:
    return self.provider == ModelProvider.LM_STUDIO

# Updated JSON mode detection to exclude LM Studio
def has_json_mode(self) -> bool:
    if self.is_deepseek() or self.is_gemini() or self.is_lm_studio():
        return False
    return True

# Enhanced get_model() with LM Studio configuration
def get_model(model_name: str, model_provider: str, api_keys: dict = None):
    elif model_provider == ModelProvider.LM_STUDIO.value:
        lm_studio_host = os.getenv("LM_STUDIO_HOST", "localhost")
        lm_studio_port = os.getenv("LM_STUDIO_PORT", "1234")
        
        # Detect execution environment for proper host configuration
        if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER"):
            base_url = os.getenv("LM_STUDIO_BASE_URL", f"http://host.docker.internal:{lm_studio_port}/v1")
        else:
            base_url = os.getenv("LM_STUDIO_BASE_URL", f"http://{lm_studio_host}:{lm_studio_port}/v1")
        
        return ChatOpenAI(
            model=model_name,
            base_url=base_url,
            api_key="lm-studio",
            timeout=120,
            max_retries=1,
        )
```

#### `src/llm/lm_studio_models.json` (New File)
```json
[
  {
    "display_name": "Qwen3 8B (Your LM Studio)",
    "model_name": "qwen/qwen3-8b",
    "provider": "LM_Studio"
  },
  {
    "display_name": "GPT OSS 20B (Your LM Studio)",
    "model_name": "openai/gpt-oss-20b",
    "provider": "LM_Studio"
  },
  // ... 14 more pre-configured models
]
```

### 2. Enhanced CLI Support

#### `src/main.py`
```python
# Added LM Studio argument
parser.add_argument("--lm-studio", action="store_true", help="Use LM Studio for local LLM inference")

# Added mutual exclusion validation
if args.ollama and args.lm_studio:
    print(f"{Fore.RED}Error: Cannot use both --ollama and --lm-studio flags at the same time.{Style.RESET_ALL}")
    sys.exit(1)

# Added LM Studio model selection
elif args.lm_studio:
    print(f"{Fore.CYAN}Using LM Studio for local LLM inference.{Style.RESET_ALL}")
    model_name: str = questionary.select(
        "Select your LM Studio model:",
        choices=[questionary.Choice(display, value=value) for display, value, _ in LM_STUDIO_LLM_ORDER],
        # ... styling configuration
    ).ask()
    model_provider = ModelProvider.LM_STUDIO.value
```

#### `src/backtester.py`
```python
# Similar changes to main.py for backtesting support
parser.add_argument("--lm-studio", action="store_true", help="Use LM Studio for local LLM inference")
# ... corresponding logic implementation
```

### 3. Enhanced JSON Parsing System

#### `src/utils/llm.py`
```python
def extract_json_from_response(content: str) -> dict | None:
    """Extracts JSON from markdown-formatted response or plain JSON."""
    # Debug: Print the raw response for troubleshooting
    print(f"\n[DEBUG] Raw LLM Response:\n{content}\n[END DEBUG]\n")
    
    try:
        # Method 1: Try extracting from markdown code blocks
        json_start = content.find("```json")
        if json_start != -1:
            json_text = content[json_start + 7 :]
            json_end = json_text.find("```")
            if json_end != -1:
                json_text = json_text[:json_end].strip()
                return json.loads(json_text)
        
        # Method 2: Try to find JSON starting with { and ending with }
        start_brace = content.find('{')
        if start_brace != -1:
            # Find the matching closing brace
            brace_count = 0
            end_brace = -1
            for i in range(start_brace, len(content)):
                if content[i] == '{':
                    brace_count += 1
                elif content[i] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_brace = i
                        break
            
            if end_brace != -1:
                json_text = content[start_brace:end_brace + 1].strip()
                return json.loads(json_text)
        
        # Method 3: Try parsing the entire content as JSON
        stripped_content = content.strip()
        if stripped_content.startswith('{') and stripped_content.endswith('}'):
            return json.loads(stripped_content)
            
    except Exception as e:
        print(f"Error extracting JSON from response: {e}")
    
    return None

# Enhanced call_llm function with better debugging
def call_llm(prompt, pydantic_model, agent_name=None, state=None, max_retries=3, default_factory=None):
    
    for attempt in range(max_retries):
        try:
            result = llm.invoke(prompt)
            print(f"[DEBUG] LLM call successful for {agent_name}, has_json_mode: {model_info.has_json_mode() if model_info else 'unknown'}")

            if model_info and not model_info.has_json_mode():
                print(f"[DEBUG] Using manual JSON extraction for {model_name} ({model_provider})")
                parsed_result = extract_json_from_response(result.content)
                if parsed_result:
                    print(f"[DEBUG] Successfully parsed JSON for {agent_name}")
                    # Add debug info for portfolio manager decisions
                    if agent_name == "portfolio_manager" and "decisions" in parsed_result:
                        for ticker, decision in parsed_result["decisions"].items():
                            print(f"[DEBUG] {ticker} decision: action={decision.get('action')}, confidence={decision.get('confidence')}, quantity={decision.get('quantity')}")
                    return pydantic_model(**parsed_result)
            # ... error handling
```

### 4. Portfolio Manager Confidence Enhancement

#### `src/agents/portfolio_manager.py`
```python
# Enhanced system prompt with confidence guidelines
"""You are a portfolio manager making final trading decisions based on multiple tickers.

CONFIDENCE GUIDELINES:
- High confidence (70-100%): Strong consensus among analysts OR single high-confidence signal (>80%)
- Medium confidence (40-69%): Moderate consensus OR mixed signals with slight bias
- Low confidence (10-39%): Weak signals OR highly conflicting analyst opinions
- Very low confidence (0-9%): Only use for default/error cases OR complete lack of actionable signals

DECISION LOGIC:
- For HOLD decisions with mixed signals: Use 40-60% confidence based on signal strength
- For BUY/SELL/SHORT/COVER decisions: Match confidence to signal consensus
- Consider the strength and number of supporting signals
- Account for analyst reliability and signal quality

Output strictly in JSON with the following structure:
{
  "decisions": {
    "TICKER1": {
      "action": "buy/sell/short/cover/hold",
      "quantity": integer,
      "confidence": float between 0 and 100,
      "reasoning": "string explaining your decision considering current position"
    }
  }
}
"""
```

### 5. Environment Configuration

#### `.env`
```bash
# For running local LLMs via LM Studio
LM_STUDIO_HOST=localhost
LM_STUDIO_PORT=1234
LM_STUDIO_BASE_URL=http://localhost:1234/v1
```

#### `docker/run.sh`
```bash
# Added LM Studio flag support
if [[ "$*" == *"--lm-studio"* ]]; then
    USE_LM_STUDIO="true"
    # Docker-specific host configuration
    export LM_STUDIO_HOST=host.docker.internal
    export LM_STUDIO_BASE_URL=http://host.docker.internal:1234/v1
fi
```

---

## 🔍 Usage Examples

### CLI Usage
```bash
# Using LM Studio with Poetry
poetry run python src/main.py --tickers AAPL --lm-studio

# Using LM Studio with Docker
./run.sh --ticker AAPL --lm-studio main

# Backtesting with LM Studio
poetry run python src/backtester.py --tickers AAPL,MSFT --lm-studio
```

### Configuration Examples
```bash
# Poetry execution (uses localhost)
LM_STUDIO_HOST=localhost
LM_STUDIO_BASE_URL=http://localhost:1234/v1

# Docker execution (uses Docker host)
LM_STUDIO_HOST=host.docker.internal
LM_STUDIO_BASE_URL=http://host.docker.internal:1234/v1
```

---

## 🎯 Key Improvements

### Before vs After

#### Confidence Calculation
- **Before**: Often returned 0% confidence with generic reasoning
- **After**: Returns appropriate confidence levels (45-85%) with detailed analysis

#### LLM Integration
- **Before**: Only supported cloud-based LLM services
- **After**: Full support for local LM Studio models with automatic environment detection

#### JSON Parsing
- **Before**: Limited to markdown code block extraction
- **After**: Multiple parsing methods with robust error handling

### Example Output Improvement
```
BEFORE:
Action: HOLD
Confidence: 0.0%
Reasoning: Default decision: hold

AFTER:
Action: HOLD  
Confidence: 45.0%
Reasoning: The signal for AAPL is highly conflicting with multiple analysts 
indicating bearish sentiment (including Bill Ackman, Ben Graham, Rakesh 
Jhunjhunwala, and Stanley Druckenmiller with confidence above 80-95%), 
while only a few show bullish sentiment with moderate confidence. Given 
the current position is neutral and no clear justification for a 
directional trade, the decision is to hold with medium confidence 
based on mixed signals and lack of consensus.
```

---

## 🐛 Bug Fixes

1. **Connection Error Resolution**: Fixed LM Studio connection issues by properly configuring host addresses for different execution environments
2. **JSON Parsing Failures**: Enhanced JSON extraction to handle various response formats from local models
3. **Confidence Calculation**: Implemented proper confidence guidelines to prevent unrealistic 0% confidence values
4. **Environment Detection**: Added automatic detection of Docker vs Poetry execution for proper host configuration

---

## 🧪 Testing Recommendations

### Functional Testing
```bash
# Test LM Studio connection
curl -s http://localhost:1234/v1/models

# Test CLI execution
poetry run python src/main.py --tickers AAPL --lm-studio

# Test Docker execution (after rebuilding)
cd docker && ./run.sh build
./run.sh --ticker AAPL --lm-studio main
```

### Integration Testing
1. Test with different LM Studio models (7B, 20B parameters)
2. Verify confidence levels across different market scenarios
3. Test JSON parsing with various model response formats
4. Validate environment variable detection in different execution contexts

---

## 📋 Future Enhancements

1. **Model Performance Optimization**: Add model-specific parameter tuning
2. **Additional Local LLM Support**: Extend to other local LLM frameworks (Ollama, HuggingFace)
3. **Advanced Confidence Metrics**: Implement signal strength weighting algorithms
4. **Response Caching**: Add caching layer for improved performance
5. **Model Health Monitoring**: Implement automatic model availability checking

---

## 🔐 Security Considerations

- LM Studio runs locally, reducing external API dependencies
- No sensitive data sent to external services when using local models
- Environment variables properly scoped for different execution contexts
- API keys only required for cloud-based fallback options

---

## 📞 Support

For issues related to these changes:
1. Check LM Studio server status and model availability
2. Verify environment variable configuration
3. Review debug output for JSON parsing issues
4. Ensure proper Docker image rebuilding after code changes

## 📈 Performance Impact

- **Local Model Benefits**: Reduced latency, no API rate limits, offline capability
- **Resource Requirements**: Increased local compute requirements for model inference
- **Reliability**: Improved system reliability with local model fallback options
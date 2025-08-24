# LM Studio Quick Start Guide

## 🚀 Getting Started with LM Studio

This guide helps you quickly set up and use the AI Hedge Fund system with your local LM Studio models.

---

## 📋 Prerequisites

### 1. Install LM Studio
- Download from [lmstudio.ai](https://lmstudio.ai/)
- Install and launch the application
- Download at least one model (recommended: 7B-8B parameter models for better performance)

### 2. Start LM Studio Server
1. Open LM Studio
2. Navigate to **Local Server** tab
3. Select a model from your downloaded models
4. Click **Start Server**
5. Verify server is running on `http://localhost:1234`

### 3. Verify Connection
```bash
# Test if LM Studio is accessible
curl -s http://localhost:1234/v1/models
```

You should see a JSON response listing your available models.

---

## ⚡ Quick Commands

### Basic Usage
```bash
# Run with single ticker using LM Studio
poetry run python src/main.py --tickers AAPL --lm-studio

# Run with multiple tickers
poetry run python src/main.py --tickers AAPL,MSFT,NVDA --lm-studio

# Run backtesting with LM Studio
poetry run python src/backtester.py --tickers AAPL --lm-studio
```

### Docker Usage
```bash
# Build Docker image (required after code changes)
cd docker && ./run.sh build

# Run with Docker
./run.sh --ticker AAPL --lm-studio main

# Run backtesting with Docker
./run.sh --ticker AAPL --lm-studio backtest
```

---

## 🔧 Configuration

### Environment Variables

#### For Poetry (Direct) Execution
```bash
# .env file
LM_STUDIO_HOST=localhost
LM_STUDIO_PORT=1234
LM_STUDIO_BASE_URL=http://localhost:1234/v1
```

#### For Docker Execution
```bash
# .env file (automatically handled)
LM_STUDIO_HOST=host.docker.internal
LM_STUDIO_PORT=1234
LM_STUDIO_BASE_URL=http://host.docker.internal:1234/v1
```

---

## 🎯 Model Recommendations

### Performance vs Quality Tradeoffs

| Model Size | Response Time | Quality | Recommended Use |
|------------|---------------|---------|-----------------|
| 4B-7B      | 2-4 seconds   | Good    | Quick testing, development |
| 8B-13B     | 4-8 seconds   | Better  | **Recommended for production** |
| 20B+       | 8-15 seconds  | Best    | High-quality analysis (if hardware allows) |

### Pre-configured Models
The system includes these pre-configured models in `src/llm/lm_studio_models.json`:

- **Qwen3 8B** (Recommended) - Good balance of speed and quality
- **GPT OSS 20B** - Higher quality, slower response
- **Llama 3.1 8B Instruct** - Well-optimized for instruction following
- **Mistral 7B Instruct** - Fast and efficient
- **Phi-3 Medium** - Microsoft's efficient model

---

## 📊 Understanding Output

### Confidence Levels Explained
The Portfolio Manager now provides meaningful confidence levels:

- **High (70-100%)**: Strong consensus among analysts
- **Medium (40-69%)**: Mixed signals with slight bias ✅ **Most common for HOLD decisions**
- **Low (10-39%)**: Conflicting signals
- **Very Low (0-9%)**: Only for error cases

### Sample Output
```
TRADING DECISION: [AAPL]
+------------+----------------------------------------------+
| Action     | HOLD                                         |
| Quantity   | 0                                            |
| Confidence | 45.0%                                        | ← Meaningful confidence
| Reasoning  | Multiple analysts show bearish sentiment     |
|            | with high confidence, while few show bullish |
|            | sentiment. Given mixed signals and neutral   |
|            | position, holding is appropriate.            | ← Detailed reasoning
+------------+----------------------------------------------+
```

---

## 🛠️ Troubleshooting

### Common Issues

#### 1. "Connection Error"
**Problem**: Cannot connect to LM Studio
```bash
# Check if LM Studio server is running
curl http://localhost:1234/v1/models

# If no response:
# 1. Open LM Studio app
# 2. Go to Local Server tab
# 3. Start the server
# 4. Verify port is 1234
```

#### 2. "No trading decisions available"
**Problem**: System returns empty decisions
```bash
# This should no longer happen with the updates
# If it does, check the debug output:
grep "DEBUG.*JSON" output.log

# Look for parsing errors or connection issues
```

#### 3. "Request timed out"
**Problem**: Model responses are too slow
```bash
# Solutions:
# 1. Use a smaller model (4B-8B parameters)
# 2. Close other applications using GPU/CPU
# 3. Increase timeout in .env:
#    LM_STUDIO_TIMEOUT=180
```

#### 4. Docker Connection Issues
**Problem**: Docker can't reach LM Studio
```bash
# Verify Docker networking:
docker run --rm --network=host curlimages/curl:latest \
  curl -s http://host.docker.internal:1234/v1/models

# If fails, ensure LM Studio allows external connections
```

### Debug Mode
Enable verbose debugging:
```bash
# Add to your command:
poetry run python src/main.py --tickers AAPL --lm-studio --show-reasoning

# Or set environment variable:
export DEBUG_LLM_RESPONSES=true
```

---

## 💡 Tips for Best Results

### 1. Model Selection
- Start with **Qwen3 8B** for best balance
- Use smaller models for testing/development
- Upgrade to larger models only if hardware can handle it

### 2. System Resources
- Close unnecessary applications when running large models
- Monitor CPU/GPU usage during execution
- Consider RAM requirements (8GB+ recommended)

### 3. Execution Method
- Use **Poetry** for development and testing (faster startup)
- Use **Docker** for production deployment (better isolation)

### 4. Performance Optimization
```bash
# For faster repeated runs, keep LM Studio server running
# Don't restart the server between runs

# Pre-warm the model by running a small test first:
poetry run python src/main.py --tickers AAPL --lm-studio
```

---

## 🔄 Upgrading

### When You Update the Code
1. **Poetry users**: Just pull the latest changes
2. **Docker users**: Rebuild the image
   ```bash
   cd docker && ./run.sh build
   ```

### When You Update LM Studio
1. Download new models if desired
2. Update model names in your selection
3. Restart the LM Studio server
4. Test connection with curl command

---

## 📈 Performance Expectations

### Typical Execution Times

| Component | Poetry | Docker | Notes |
|-----------|--------|--------|-------|
| Startup | 5-10s | 15-30s | Docker has container overhead |
| Model Loading | 2-5s | 2-5s | Same (depends on model size) |
| Analysis per Agent | 3-8s | 3-8s | Same (depends on model) |
| Total (single ticker) | 30-60s | 45-75s | With 5-7 analysts |

### Hardware Recommendations

| Component | Minimum | Recommended | Optimal |
|-----------|---------|-------------|---------|
| RAM | 8GB | 16GB | 32GB+ |
| CPU | 4 cores | 8 cores | 12+ cores |
| GPU | None | RTX 3060 | RTX 4080+ |
| Storage | 10GB free | 50GB free | 100GB+ |

---

## 🎯 Example Workflows

### Daily Analysis Workflow
```bash
# 1. Start LM Studio server (once per day)
# 2. Run analysis for your portfolio
poetry run python src/main.py --tickers AAPL,MSFT,GOOGL --lm-studio

# 3. Review results and make informed decisions
# 4. Keep server running for additional analysis
```

### Research Workflow
```bash
# 1. Analyze individual stocks
poetry run python src/main.py --tickers TSLA --lm-studio --show-reasoning

# 2. Run backtesting for historical performance
poetry run python src/backtester.py --tickers TSLA --start-date 2024-01-01 --lm-studio

# 3. Compare different analyst combinations
```

### Development Workflow
```bash
# 1. Use smaller models for faster iteration
# 2. Enable debug output
export DEBUG_LLM_RESPONSES=true

# 3. Test with single ticker first
poetry run python src/main.py --tickers AAPL --lm-studio

# 4. Scale up after confirming functionality
```

---

## 📞 Support and Resources

- **LM Studio Documentation**: [docs.lmstudio.ai](https://docs.lmstudio.ai)
- **Model Hub**: [huggingface.co](https://huggingface.co)
- **System Requirements**: Check `IMPLEMENTATION_GUIDE.md` for detailed specs
- **Troubleshooting**: See debug output and logs for specific error messages

---

**Happy Trading with Local LLMs! 🚀**
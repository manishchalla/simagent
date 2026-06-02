# SETUP.md — Installation & Development Guide

**SimAgent 2026 · Python 3.11+ · Free · No APIs Required**

---

## Quick Start (5 minutes)

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/simagent.git
cd simagent
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Tests (Verify Installation)
```bash
python tests/test_phase0.py
python tests/test_phase1.py
python tests/test_phase2.py
python tests/test_phase3.py
```

All tests should pass (green checkmarks).

### 5. Launch Application
```bash
streamlit run ui/app.py
```

Open: **http://localhost:8501**

---

## System Requirements

### Minimum
- Python 3.11 or 3.12
- 4 GB RAM
- 500 MB disk space
- Modern browser (Chrome, Firefox, Safari, Edge)

### Recommended
- Python 3.12 (latest)
- 8 GB RAM
- SSD (for faster startup)
- Windows 10+, macOS 11+, or Linux (Ubuntu 20.04+)

### Not Required
- GPU (all CPU)
- Docker (optional, for deployment)
- Internet connection (all local)
- API keys (LLM optional)

---

## Installation by Platform

### Windows

```powershell
# Open PowerShell as Admin (optional for some Python versions)

# 1. Check Python version
python --version  # Should be 3.11 or 3.12

# 2. Create venv
python -m venv venv

# 3. Activate
.\venv\Scripts\activate
# You should see (venv) prefix in terminal

# 4. Upgrade pip
python -m pip install --upgrade pip

# 5. Install requirements
pip install -r requirements.txt

# 6. Run tests
python tests\test_phase0.py
python tests\test_phase1.py
python tests\test_phase2.py
python tests\test_phase3.py

# 7. Launch
streamlit run ui/app.py
```

### macOS / Linux

```bash
# 1. Check Python
python3 --version  # Should be 3.11 or 3.12

# 2. Create venv
python3 -m venv venv

# 3. Activate
source venv/bin/activate
# You should see (venv) prefix in terminal

# 4. Upgrade pip
python -m pip install --upgrade pip

# 5. Install requirements
pip install -r requirements.txt

# 6. Run tests
python tests/test_phase0.py
python tests/test_phase1.py
python tests/test_phase2.py
python tests/test_phase3.py

# 7. Launch
streamlit run ui/app.py
```

### Docker

```bash
# Build image
docker build -t simagent .

# Run container
docker run -p 8501:8501 simagent

# Open: http://localhost:8501
```

Check Docker version:
```bash
docker --version  # Should be 20.10+
```

---

## Optional: LLM Integration

SimAgent works **offline by default**. To enable AI reasoning:

### Get Free Groq API Key

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (free tier: 1000+ requests/month)
3. Copy your API key

### Set Environment Variable

**Windows (PowerShell):**
```powershell
$env:GROQ_API_KEY = "your_key_here"
streamlit run ui/app.py
```

**macOS / Linux (Bash):**
```bash
export GROQ_API_KEY="your_key_here"
streamlit run ui/app.py
```

**Persistent (Windows - System Settings):**
1. Search "Environment Variables"
2. Click "Edit the system environment variables"
3. Click "Environment Variables..." button
4. Click "New..." under User variables
5. Variable name: `GROQ_API_KEY`
6. Variable value: `your_key_here`
7. Click OK and restart terminal

**Persistent (macOS / Linux):**
```bash
echo 'export GROQ_API_KEY="your_key_here"' >> ~/.bashrc
source ~/.bashrc
```

---

## Troubleshooting

### Python Version Wrong
```
Error: Python 3.10 or lower not compatible
```
**Fix:** Install Python 3.11 or 3.12 from [python.org](https://www.python.org)

### Pip Not Found
```
Error: 'pip' is not recognized / pip: command not found
```
**Fix (Windows):**
```powershell
python -m pip install --upgrade pip
```

**Fix (Mac/Linux):**
```bash
python3 -m pip install --upgrade pip
```

### Virtual Environment Not Activating
**Windows:**
```powershell
# Check execution policy
Get-ExecutionPolicy

# If Restricted, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then activate:
.\venv\Scripts\activate
```

**Mac/Linux:**
```bash
# Make script executable
chmod +x venv/bin/activate

# Then activate:
source venv/bin/activate
```

### Streamlit Port Already in Use
```
Error: Address already in use (port 8501)
```
**Fix:**
```bash
# Kill existing process
lsof -ti:8501 | xargs kill -9  # Mac/Linux

# Or use different port
streamlit run ui/app.py --server.port 8502
```

**Fix (Windows):**
```powershell
# Find process on port 8501
netstat -ano | findstr :8501

# Kill it (replace PID with actual process ID)
taskkill /PID <PID> /F
```

### Tests Failing
```
Error: ImportError: No module named 'plotly'
```
**Fix:**
```bash
# Reinstall requirements
pip install --upgrade -r requirements.txt

# Or clean install
pip uninstall -r requirements.txt -y
pip install -r requirements.txt
```

### Slow on First Run
**Expected:** First launch takes ~10-15 seconds (Streamlit compilation)

**Subsequent runs:** < 1 second (cached)

---

## Development Workflow

### 1. Make Changes to Code
```bash
# Edit files in your IDE
# e.g., vi physics/engine.py
```

### 2. Run Tests
```bash
# Test your changes
python tests/test_phase0.py
python tests/test_phase1.py
python tests/test_phase2.py
python tests/test_phase3.py
```

### 3. Test UI Changes
```bash
# Streamlit auto-reloads on file change
streamlit run ui/app.py

# Edit files in IDE while Streamlit is running
# Press 'R' in browser or refresh page to see changes
```

### 4. Commit to Git
```bash
git add .
git commit -m "[DOMAIN] Brief description

- Bullet point changes
- Fixes issue #123"

git push origin main
```

---

## Project Structure

```
simagent/
├── agent/
│   ├── __init__.py
│   ├── compliance.py          # Standards validation
│   ├── llm.py                 # LLM integration (Groq)
│   ├── optimizer.py           # Goal parsing + optimization
│   ├── pareto.py              # Multi-objective tradeoffs
│   └── report.py              # PDF generation
├── physics/
│   ├── __init__.py
│   ├── domains.py             # 9 simulation wrappers
│   ├── engine.py              # Core physics algorithms
│   └── visualizer.py          # Plotly charts
├── ui/
│   ├── __init__.py
│   └── app.py                 # Streamlit interface
├── tests/
│   ├── test_phase0.py         # Materials & geometry
│   ├── test_phase1.py         # Physics validation
│   ├── test_phase2.py         # Optimization
│   └── test_phase3.py         # Compliance
├── data/
│   └── materials.csv          # Material properties
├── docs/
│   └── rules/                 # Engineering standards
│       ├── ASME_B106_1M_SHAFTS.md
│       ├── ASME_BPVC_VIII_PRESSURE.md
│       ├── AISC_360_22_STEEL.md
│       ├── ASCE_7_22_WIND.md
│       ├── NEC_2023_IEC_60364_CABLE.md
│       └── IPC_2221B_PCB.md
├── outputs/                   # Generated reports
├── Dockerfile                 # Container config
├── .gitignore                 # Git exclusions
├── .github/
│   └── workflows/
│       └── test.yml           # CI/CD pipeline
├── CONTRIBUTING.md            # Developer guide
├── SKILLS.md                  # Capabilities documentation
├── ARCHITECTURE.md            # Design documentation
├── LICENSE                    # MIT license
├── README.md                  # Quick start
├── requirements.txt           # Python dependencies
└── SETUP.md                   # This file
```

---

## Adding New Simulations

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed steps.

Quick summary:
1. Add physics in `physics/engine.py`
2. Wrap in `physics/domains.py`
3. Add compliance in `agent/compliance.py`
4. Add optimizer in `agent/optimizer.py`
5. Wire in `ui/app.py`
6. Add tests in `tests/test_phaseX.py`

---

## Updating Materials Database

Edit `data/materials.csv`:

```csv
Material,E_GPa,Yield_MPa,Density_kg_m3,Cost_USD_per_kg,Thermal_W_mK,Resistivity_ohm_m
Steel,200,250,7850,2.5,50,0.000000172
NewMaterial,150,300,2500,5.0,100,0.000000050
```

Then reload in `physics/engine.py`:
```python
db = load_materials()
new_material = db["NewMaterial"]
```

---

## Performance Tuning

### Optimize Simulation Speed
- Reduce sweep resolution in `agent/optimizer.py`
- Use NumPy vectorization (already done)
- Consider XGBoost surrogate models (Phase 6)

### Optimize UI Responsiveness
- Cache Streamlit results: `@st.cache_data`
- Reduce chart resolution
- Lazy-load visualizations

### Optimize Docker Image
- Use `python:3.12-slim` (already done)
- Multi-stage builds for production
- Minimal pip installs

---

## Release Checklist

Before tagging a version:

```bash
# 1. Run all tests
python tests/test_phase0.py && \
python tests/test_phase1.py && \
python tests/test_phase2.py && \
python tests/test_phase3.py

# 2. Check linting (optional)
pip install flake8 black
black agent/ physics/ ui/ tests/
flake8 agent/ physics/ ui/ tests/

# 3. Update version in README
# 4. Update CHANGELOG
# 5. Build Docker image
docker build -t simagent:v1.0 .

# 6. Tag release
git tag -a v1.0 -m "Release version 1.0"
git push origin v1.0

# 7. Push to registry (if using Docker Hub)
docker tag simagent:v1.0 username/simagent:v1.0
docker push username/simagent:v1.0
```

---

## Getting Help

- 📖 [README.md](README.md) — Quick start & usage
- 🏗️ [ARCHITECTURE.md](ARCHITECTURE.md) — Design & internals
- 📚 [SKILLS.md](SKILLS.md) — Capabilities & use cases
- 🤝 [CONTRIBUTING.md](CONTRIBUTING.md) — Development guide
- 📋 [docs/rules/](docs/rules/) — Engineering standards
- 🧪 [tests/](tests/) — Working examples
- 💬 Open an issue on GitHub

---

**Happy engineering!** 🚀

# Contributing to SimAgent

Thank you for your interest in contributing to SimAgent! We welcome contributions from engineers, developers, and AI practitioners.

## How to Contribute

### 1. **Report Bugs**
Found an issue? Open a GitHub issue with:
- Description of the problem
- Steps to reproduce
- Expected vs. actual behavior
- SimAgent version and Python version
- Platform (Windows/Mac/Linux)

### 2. **Suggest Features**
Have an idea? Please check if it's already requested, then open an issue with:
- Clear description of the feature
- Why it's useful
- Example use case (if simulation-related, specify domain: Mechanical/Civil/Electrical)

### 3. **Submit Code**

#### Setup
```bash
git clone https://github.com/yourusername/simagent.git
cd simagent
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

#### Run Tests Before Submitting
```bash
python tests/test_phase0.py
python tests/test_phase1.py
python tests/test_phase2.py
python tests/test_phase3.py
```

All tests must pass. Add new tests if adding features.

#### Code Style
- Follow PEP 8
- Use type hints where reasonable
- Add docstrings to functions and classes
- Keep functions focused and under 50 lines when possible
- No nested backslashes or quotes in f-strings (Python 3.11 compatibility)

#### Commit Message Format
```
[DOMAIN] Brief description

Longer explanation if needed.
- Bullet points for changes
- References to issues (#123)

Domain: [Mechanical] [Civil] [Electrical] [Agent] [UI] [Core]
```

Example:
```
[Mechanical] Add fatigue analysis to shaft simulation

- Implements Goodman diagram for infinite-life prediction
- Compares stress range to endurance limit from material database
- Fixes issue #42
```

### 4. **Add a New Simulation Domain**

Simulations live in `physics/domains.py`. To add a new one:

1. **Implement physics engine** in `physics/engine.py`
   - Follow existing functions: clear inputs → validated outputs
   - Include error handling for edge cases
   - Add cost estimation

2. **Create simulation wrapper** in `physics/domains.py`
   ```python
   def sim_your_simulation(inputs_dict) -> dict:
       """Your simulation. Returns {'param': value, ...}"""
       # Validate inputs
       # Run physics
       # Calculate cost
       return result
   ```

3. **Add compliance checks** in `agent/compliance.py`
   ```python
   def check_your_simulation(result: dict) -> ComplianceReport:
       report = ComplianceReport("Your Simulation", "Mechanical")
       # Add CheckResult objects for each standard
       return report
   ```

4. **Add optimizer** in `agent/optimizer.py`
   ```python
   def optimize_your_simulation(goal_dict, materials_db) -> list:
       # Sweep parameters and find best designs
       # Return sorted list of results
   ```

5. **Add to UI** in `ui/app.py`
   - Add to simulation selector
   - Add domain-specific parameters
   - Link compliance checks

6. **Add tests** in `tests/test_phaseX.py`
   - Test physics correctness
   - Test constraint checking
   - Test optimization

### 5. **Improve Standards Coverage**

Standards are defined in `agent/compliance.py`. To update or add standards:

1. Find the relevant `check_*()` function
2. Add new `_chk()` or `_warn()` calls for new rules
3. Reference the standard document (e.g., "ASME B106.1M §3.2.1")
4. Include the actual formula/threshold from the standard
5. Test with known edge cases

Current standards:
- Mechanical: ASME B106.1M, ASME BPVC VIII, IEC 60749-15
- Civil: AISC 360-22, ASCE 7-22, IBC 2021
- Electrical: NEC 310, IEC 60364, IPC-2221B, IEC 60076

## Pull Request Process

1. **Fork** the repository
2. **Create branch**: `git checkout -b feature/your-feature-name`
3. **Commit** with clear messages
4. **Test** locally — all tests must pass
5. **Push** to your fork
6. **Open PR** with:
   - Description of changes
   - Link to related issues
   - Screenshots/gifs if UI changes
   - Test results

## Code Review Guidelines

We'll review for:
- ✅ Correctness of physics/compliance logic
- ✅ Code readability and style
- ✅ Test coverage
- ✅ Documentation
- ✅ Performance (no N² algorithms unless unavoidable)

## Questions?

- 💬 Open a discussion on GitHub
- 📧 Check README for contact info
- 🐛 Read existing issues — your question may already be answered

## License

By contributing, you agree that your code will be licensed under the MIT License.

---

**Thank you for making SimAgent better!** 🚀

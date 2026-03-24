# UC-OA: Complaint Classifier

Civic complaint triage agent that classifies citizen complaints by category (Roads, Water, Sanitation etc.) and severity (Critical, High, Medium, Low) using Claude API.

## Quick Start

```bash
pip install anthropic  # API key via env ANTHROPIC_API_KEY
python classifier.py test_pune.csv
```

## Files

- `agents.md` - Agent spec  
- `classifier.py` - Main script (batch classifies CSV files)  
- `skills.md` - Prompts & validation logic  
- `TODO.md` - GitHub push tracker  

## Output

Classified CSV with added columns: `category`, `severity`, `reason`.

See `agents.md` for categories/severity rules.

Built for municipal complaint portals. CRAFT loop for validation included.


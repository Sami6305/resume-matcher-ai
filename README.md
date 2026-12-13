# resume-matcher-ai

Reproducible synthetic data + tests. CPU only, no API keys.

## Setup (3 steps)
```bash
# 1. Create & activate venv, install pinned deps
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Generate data (seed=42) -> data/synthetic/*.jsonl
python src/matcher/data_gen.py

# 3. Run tests
pytest -v
```

## Data
- `candidates.jsonl` (300), `jobs.jsonl` (60), `applications.jsonl` (1,200, 6-month window)
- Includes messy casing, whitespace, aliases (Node.js/NodeJS) and sparse fresh-grad profiles.
- Copy `.env.example` to `.env` if needed. Never commit real keys.
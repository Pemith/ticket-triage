# IT ticket triage (work in progress)

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python scripts/generate_data.py
    pytest -s tests
    python pipeline/pipeline.py --role-arn <role ARN>

All data is synthetic.

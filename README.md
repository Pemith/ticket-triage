# IT Ticket Triage Assistant

Classifies an IT ticket to a resolving team and drafts a handover note with a foundation model. All data is synthetic and all personal details are fabricated.

## Architecture

```mermaid
flowchart LR
  subgraph Release
    D[Synthetic data] --> T[Train] --> E[Evaluate] --> G{Release gate}
    G -- fail --> X[Stop]
    G -- pass --> R[Model Registry: pending] --> A[Manual approval]
    A --> W[GitHub Actions deploy, OIDC] --> S[Serverless endpoint]
  end
  subgraph Request
    U[Analyst ticket] --> P[Local PII redaction] --> I[Guardrail: input]
    I --> S --> F[Gemini API] --> V[Schema and safety checks] --> O[Guardrail: output] --> H[Analyst review]
    I -- blocked or down --> B[Template fallback]
    F -- error --> B
    V -- invalid --> B
  end
```

## Layout
| Path | Contents |
|---|---|
| `src/` | Training, evaluation and inference code |
| `pipeline/` | SageMaker pipeline with the release gate |
| `deploy/`, `.github/workflows/` | Deployment, invocation, CI/CD |
| `app/` | Redaction, guardrail, foundation model, validation |
| `data/`, `tests/` | Synthetic data and tests |
| `docs/` | Technical note and evidence |

## Setup and execution
Prerequisites: an AWS account (us-east-1), a Gemini API key and a SageMaker execution role named `TicketTriageSageMakerRole` with `AmazonSageMakerFullAccess`. The deploy workflow and OIDC script contain this account ID and repository name; change them to reuse elsewhere.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_data.py          # optional, data is committed
pytest -s tests
export AWS_DEFAULT_REGION=us-east-1
python pipeline/pipeline.py --role-arn <SageMaker role ARN>
bash scripts/setup_github_oidc.sh        # once
```

Approve the version in Model Registry, then run the **deploy-model** workflow with its ARN.

```bash
python deploy/invoke.py                  # authenticated
python deploy/invoke.py --unsigned       # rejected (403)
python scripts/create_guardrail.py       # once
read -rsp "Gemini key: " GEMINI_API_KEY; export GEMINI_API_KEY
python app/triage.py "The VPN keeps disconnecting"
python app/triage.py "The VPN keeps disconnecting" --simulate fm-down   # or bad-output, unsafe-output
```

The foundation model is Gemini by default. `FM_PROVIDER=bedrock` uses Amazon Nova Lite instead, if the account's Bedrock token limits allow.

## Rollback
Run **deploy-model** with the previous Approved ARN, then verify:

```bash
name=$(aws sagemaker describe-endpoint --endpoint-name ticket-triage --query EndpointConfigName --output text)
aws sagemaker describe-model --model-name "$name" --query 'Containers[0].ModelPackageName'
```

## Evidence
See [`docs/evidence/`](docs/evidence/) and the [Actions runs](https://github.com/Pemith/ticket-triage/actions). See also the [technical note](docs/technical-note.md).

## Reuse and contributions
No workshop code is reused. Open-source libraries: scikit-learn, pandas, boto3, SageMaker Python SDK, pytest. I set up the cloud account and repository and ran, checked and deployed the solution.

## Clean up
`bash scripts/cleanup.sh`, then delete the model packages and the `sagemaker-us-east-1-<account>` bucket in the console.

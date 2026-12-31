# Technical Decision Note: IT Ticket Triage Assistant

## Architecture and implementation
A TF-IDF and logistic regression classifier (scikit-learn) recommends a team: network, security, application or hardware. It is small, fast and cheap to serve. Training and evaluation run as SageMaker Pipelines processing jobs on ml.t3.medium. Deployment is a separate GitHub Actions workflow to a SageMaker serverless endpoint (no idle instances). GitHub signs in to AWS through OIDC, so no long-lived keys are stored. Endpoint calls require IAM-signed requests. Google's Gemini API (gemini-3.5-flash-lite), a managed foundation model, drafts the summary and handover note. Amazon Bedrock was the first choice (see below). Only redacted, synthetic text leaves AWS, the Bedrock guardrail still screens input and output, and the API key is read from an environment variable.

## Registration and release criteria
Evaluation uses 40 hand-written tickets (10 per team) that are not generated from the training templates. A model is registered only if **macro-F1 >= 0.80** (all teams matter equally) and **security recall >= 0.90** (a missed security ticket is the costliest error). A model failing either is not registered; a local test trains on shuffled labels and confirms rejection. Registered versions are PendingManualApproval. The deployment script refuses any version that is not Approved, then checks the live endpoint configuration and four fixed test tickets.

## Foundation model safety controls
- **Sensitive data:** local regular expressions mask emails, phone numbers, ID, card and IP numbers and stated passwords. A Bedrock guardrail then masks names and other personal data, before the classifier or foundation model sees the text. Ticket text is not logged.
- **Prompt injection:** the guardrail's prompt-attack filter runs on input, and the system prompt treats the ticket as untrusted data.
- **Output:** only an exact JSON schema with length limits and allowed urgency values is accepted. Links and advice to weaken security or send passwords are rejected, and accepted text passes through the guardrail again. Output is a draft for an analyst; security and low-confidence tickets are flagged for review.

## Failure handling
Calls have connection and read timeouts and limited retries. If the input safety check fails, nothing is sent to any model (fail closed). If the classifier fails, the team is "unassigned". If the foundation model is throttled, unavailable or returns invalid output, the user sees a labelled template, keeps any classification and is asked to review manually.

## Rollback and verification
Run the deployment workflow with the ARN of the previous Approved version. Verify that (1) the workflow reports that version live and passes the test tickets, and (2) the endpoint's model references that model package ARN. Then mark the faulty version Rejected so it cannot be redeployed. A failed smoke test fails the workflow but does not roll back automatically.

## Challenges and resolutions
- **No training quota** for ml.m5.large: training moved to a processing job, with inference code packaged in the model so no repack job is needed.
- **Bedrock throttling:** other models and regions also failed, so the summary step moved to Gemini.
- **Names not masked:** guardrail input and output actions are now set to anonymise.
- **Model overload** (HTTP 503): the fallback held; a lighter Gemini model is now the default.

## Limitations
Training data is synthetic and simple, so scores do not predict real-world accuracy. Pattern and guardrail masking can miss personal data. The Gemini free tier may use prompts to improve Google's products, so real tickets would need a paid tier or an in-cloud model. The SageMaker role uses a broad managed policy and the application was run with root credentials; production needs least-privilege roles.

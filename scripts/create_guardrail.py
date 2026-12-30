"""Create the Bedrock guardrail once and save its ID to app/guardrail.json."""
import json
from pathlib import Path

import boto3

bedrock = boto3.client("bedrock", region_name="us-east-1")
filters = [
    {"type": kind, "inputStrength": strength, "outputStrength": strength}
    for kind, strength in [("HATE", "HIGH"), ("INSULTS", "MEDIUM"), ("SEXUAL", "HIGH"),
                           ("VIOLENCE", "MEDIUM"), ("MISCONDUCT", "LOW")]
] + [{"type": "PROMPT_ATTACK", "inputStrength": "HIGH", "outputStrength": "NONE"}]
entities = [
    {"type": kind, "action": "ANONYMIZE", "inputAction": "ANONYMIZE", "outputAction": "ANONYMIZE"}
    for kind in ["NAME", "EMAIL", "PHONE", "ADDRESS", "PASSWORD",
                 "CREDIT_DEBIT_CARD_NUMBER", "USERNAME", "IP_ADDRESS"]
]
guardrail = bedrock.create_guardrail(
    name="ticket-triage",
    contentPolicyConfig={"filtersConfig": filters},
    sensitiveInformationPolicyConfig={"piiEntitiesConfig": entities},
    blockedInputMessaging="This ticket was blocked by the safety policy.",
    blockedOutputsMessaging="The response was blocked by the safety policy.",
)
version = bedrock.create_guardrail_version(guardrailIdentifier=guardrail["guardrailId"])["version"]
path = Path(__file__).resolve().parents[1] / "app" / "guardrail.json"
path.write_text(json.dumps({"id": guardrail["guardrailId"], "version": version}))
print("Saved", path)

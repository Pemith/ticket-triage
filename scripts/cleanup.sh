#!/usr/bin/env bash
# Run only after evidence and the demo are captured. Deletes the endpoint, configs, models and guardrail.
set -uo pipefail
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
aws sagemaker delete-endpoint --endpoint-name ticket-triage
for c in $(aws sagemaker list-endpoint-configs --name-contains ticket-triage --query 'EndpointConfigs[].EndpointConfigName' --output text); do
  aws sagemaker delete-endpoint-config --endpoint-config-name "$c"
done
for m in $(aws sagemaker list-models --name-contains ticket-triage --query 'Models[].ModelName' --output text); do
  aws sagemaker delete-model --model-name "$m"
done
id=$(python3 -c 'import json;print(json.load(open("app/guardrail.json"))["id"])') &&
  aws bedrock delete-guardrail --guardrail-identifier "$id"

#!/usr/bin/env bash
# Read-only checks, apart from one tiny Bedrock call. Safe to share the output.
export AWS_DEFAULT_REGION=us-east-1
echo "--- identity"; aws sts get-caller-identity --query Arn --output text
echo "--- LabRole"; aws iam get-role --role-name LabRole --query Role.Arn --output text
echo "--- Bedrock"
aws bedrock-runtime converse --model-id amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"hello"}]}]' --query 'output.message.content[0].text'
echo "--- SageMaker m5.large quotas"
aws service-quotas list-service-quotas --service-code sagemaker \
  --query "Quotas[?starts_with(QuotaName,'ml.m5.large for')].[QuotaName,Value]" --output text

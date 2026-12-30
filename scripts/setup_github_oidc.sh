#!/usr/bin/env bash
# One-time setup: let this repo's main branch deploy to AWS without stored keys.
set -euo pipefail
REPO=Pemith/ticket-triage
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

read -rsp "Paste your GitHub token (hidden): " TOKEN; echo
# New repositories use a subject containing the numeric owner and repo IDs.
SUB=$(curl -fsS -H "Authorization: Bearer $TOKEN" "https://api.github.com/repos/$REPO" |
  python3 -c 'import json,sys; r=json.load(sys.stdin); o=r["owner"]; print("repo:%s@%s/%s@%s:ref:refs/heads/main" % (o["login"], o["id"], r["name"], r["id"]))')
unset TOKEN
echo "Trusting: $SUB"

PROVIDER="arn:aws:iam::$ACCOUNT:oidc-provider/token.actions.githubusercontent.com"
aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$PROVIDER" >/dev/null 2>&1 ||
  aws iam create-open-id-connect-provider \
    --url https://token.actions.githubusercontent.com --client-id-list sts.amazonaws.com >/dev/null

TRUST=$(cat <<JSON
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
"Principal":{"Federated":"$PROVIDER"},"Action":"sts:AssumeRoleWithWebIdentity",
"Condition":{"StringEquals":{
"token.actions.githubusercontent.com:aud":"sts.amazonaws.com",
"token.actions.githubusercontent.com:sub":"$SUB"}}}]}
JSON
)
aws iam create-role --role-name TicketTriageDeployRole --assume-role-policy-document "$TRUST" >/dev/null 2>&1 ||
  aws iam update-assume-role-policy --role-name TicketTriageDeployRole --policy-document "$TRUST"

PREFIX="arn:aws:sagemaker:us-east-1:$ACCOUNT"
POLICY=$(cat <<JSON
{"Version":"2012-10-17","Statement":[
{"Effect":"Allow","Action":["sagemaker:DescribeModelPackage","sagemaker:CreateModel"],
 "Resource":["$PREFIX:model-package/ticket-triage/*","$PREFIX:model-package-group/ticket-triage","$PREFIX:model/ticket-triage-*"]},
{"Effect":"Allow","Action":["sagemaker:CreateEndpointConfig","sagemaker:DescribeEndpointConfig","sagemaker:CreateEndpoint","sagemaker:UpdateEndpoint","sagemaker:DescribeEndpoint","sagemaker:InvokeEndpoint","sagemaker:DescribeModel","sagemaker:AddTags"],
 "Resource":["$PREFIX:model/ticket-triage*","$PREFIX:endpoint/ticket-triage*","$PREFIX:endpoint-config/ticket-triage*"]},
{"Effect":"Allow","Action":"iam:PassRole","Resource":"arn:aws:iam::$ACCOUNT:role/TicketTriageSageMakerRole",
 "Condition":{"StringEquals":{"iam:PassedToService":"sagemaker.amazonaws.com"}}}]}
JSON
)
aws iam put-role-policy --role-name TicketTriageDeployRole --policy-name deploy --policy-document "$POLICY"
echo "Done. Role: arn:aws:iam::$ACCOUNT:role/TicketTriageDeployRole"

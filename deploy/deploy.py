"""Deploy an APPROVED model version to a serverless endpoint, then verify it.

The same command performs a rollback: pass an earlier approved version's ARN.
"""
import argparse
import json
import sys
import time

import boto3

ENDPOINT = "ticket-triage"
GOLDEN = [
    ("VPN client says it is unable to connect", "network"),
    ("Antivirus warning says a trojan was detected", "security"),
    ("Payroll application gives an error on submit", "application"),
    ("Several keys on my keyboard are stuck", "hardware"),
]


def check_approved(package):
    """Refuse anything that is not an approved version of this model."""
    if package.get("ModelPackageGroupName") != ENDPOINT:
        raise SystemExit("Refused: model package is not in the ticket-triage group")
    if package.get("ModelApprovalStatus") != "Approved":
        raise SystemExit(f"Refused: status is {package.get('ModelApprovalStatus')}, not Approved")


def smoke_test(runtime):
    for text, expected in GOLDEN:
        response = runtime.invoke_endpoint(
            EndpointName=ENDPOINT, ContentType="application/json", Body=json.dumps({"text": text})
        )
        result = json.loads(response["Body"].read())
        print(f"{expected:12} -> {result}")
        if result["team"] != expected:
            raise SystemExit("Smoke test failed: roll back to the previous approved version")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-package-arn", required=True)
    parser.add_argument("--role-arn", required=True)
    args = parser.parse_args()
    sm = boto3.client("sagemaker")

    check_approved(sm.describe_model_package(ModelPackageName=args.model_package_arn))

    name = f"{ENDPOINT}-{int(time.time())}"
    sm.create_model(
        ModelName=name, ExecutionRoleArn=args.role_arn,
        Containers=[{"ModelPackageName": args.model_package_arn}],
    )
    sm.create_endpoint_config(
        EndpointConfigName=name,
        ProductionVariants=[{
            "VariantName": "live", "ModelName": name,
            "ServerlessConfig": {"MemorySizeInMB": 2048, "MaxConcurrency": 1},
        }],
    )
    try:
        sm.describe_endpoint(EndpointName=ENDPOINT)
        sm.update_endpoint(EndpointName=ENDPOINT, EndpointConfigName=name)
    except sm.exceptions.ClientError as error:
        if "Could not find endpoint" not in str(error):
            raise
        sm.create_endpoint(EndpointName=ENDPOINT, EndpointConfigName=name)
    sm.get_waiter("endpoint_in_service").wait(EndpointName=ENDPOINT)

    live = sm.describe_endpoint(EndpointName=ENDPOINT)["EndpointConfigName"]
    if live != name:
        raise SystemExit(f"Deployment did not take effect: endpoint still uses {live}")
    print(f"Live model version: {args.model_package_arn}")
    smoke_test(boto3.client("sagemaker-runtime"))


if __name__ == "__main__":
    sys.exit(main())

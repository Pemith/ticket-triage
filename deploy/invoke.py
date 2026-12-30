"""Call the endpoint with AWS credentials, or without them to show rejection."""
import json
import sys
import urllib.error
import urllib.request

import boto3

REGION = "us-east-1"
body = json.dumps({"text": "I clicked a phishing link and entered my password"})

if "--unsigned" in sys.argv:
    url = f"https://runtime.sagemaker.{REGION}.amazonaws.com/endpoints/ticket-triage/invocations"
    request = urllib.request.Request(url, data=body.encode(), headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=30)
        print("UNEXPECTED: unauthenticated call succeeded")
    except urllib.error.HTTPError as error:
        print(f"Rejected as expected: HTTP {error.code}")
else:
    runtime = boto3.client("sagemaker-runtime", region_name=REGION)
    response = runtime.invoke_endpoint(EndpointName="ticket-triage", ContentType="application/json", Body=body)
    print("Authenticated:", response["Body"].read().decode())

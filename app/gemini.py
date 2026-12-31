"""Minimal Gemini API client exposing the same converse() shape as Bedrock."""
import json
import os
import urllib.request

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
BASE_URL = "https://generativelanguage.googleapis.com"


class GeminiClient:
    def __init__(self, base_url=BASE_URL, timeout=30):
        self.base_url, self.timeout = base_url, timeout

    def converse(self, system, messages, inferenceConfig, **_):
        key = os.environ["GEMINI_API_KEY"]  # from the environment only, never committed
        body = {
            "systemInstruction": {"parts": [{"text": system[0]["text"]}]},
            "contents": [{"role": "user", "parts": [{"text": messages[0]["content"][0]["text"]}]}],
            # Generous limit because reasoning tokens count against it.
            "generationConfig": {"maxOutputTokens": 2000, "responseMimeType": "application/json"},
        }
        request = urllib.request.Request(
            f"{self.base_url}/v1beta/models/{MODEL}:generateContent",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": key},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            reply = json.load(response)
        parts = reply["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        return {"output": {"message": {"content": [{"text": text}]}}}

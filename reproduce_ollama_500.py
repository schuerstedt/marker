import requests
import json

url = "http://localhost:11434/api/generate"
model = "llama3.2-vision"

# Schema with BROKEN reference (mimicking the bug)
format_schema_broken = {
    "type": "object",
    "properties": {
        "blocks": {
            "type": "array",
            "items": {
                "$ref": "#/$defs/BlockSchema" # Reference to missing defs
            }
        }
    },
    "required": ["blocks"]
    # Missing $defs here!
}

payload = {
    "model": model,
    "prompt": "Here are some headers: []. Analyze them.",
    "stream": False,
    "format": format_schema_broken,
    "images": []
}

print("Test 6: Broken $refs (expect 500)")
try:
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

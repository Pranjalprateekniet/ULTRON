import os
import sys
from dotenv import load_dotenv
from openai import OpenAI

# Change to the project directory to find .env
os.chdir(r"d:\ULTRON")
load_dotenv()

key = os.getenv("NVIDIA_API_KEY")
if not key:
    print("ERROR: Key still not found in environment.")
    sys.exit(1)

print(f"SUCCESS: Key found (starts with: {key[:10]}...)")

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=key,
)

try:
    print("Testing connection to NVIDIA...")
    completion = client.chat.completions.create(
        model="deepseek-ai/deepseek-v3.2",
        messages=[{"role": "user", "content": "Say 'Active'"}],
        max_tokens=10
    )
    print(f"NVIDIA Response: {completion.choices[0].message.content}")
except Exception as e:
    print(f"API Error: {e}")

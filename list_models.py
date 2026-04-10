import os
from dotenv import load_dotenv
from openai import OpenAI

os.chdir(r"d:\ULTRON")
load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

try:
    print("Fetching available models...")
    models = client.models.list()
    # Find all deepseek models
    ds_models = [m.id for m in models.data if "deepseek" in m.id.lower()]
    print("Available DeepSeek models:")
    for m in ds_models:
        print(f" - {m}")
    
    # Also find a fast fallback
    llama_models = [m.id for m in models.data if "llama-3.1-8b" in m.id.lower()]
    if llama_models:
        print(f"Fast Fallback found: {llama_models[0]}")

except Exception as e:
    print(f"Error: {e}")

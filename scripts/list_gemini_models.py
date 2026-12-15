import os

from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

for model in client.models.list():
    if model.supported_actions and "generateContent" in model.supported_actions:
        print(model.name)
import os
from dotenv import load_dotenv
from google import genai


load_dotenv()


def ask_ai(question):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured in .env file.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are a neutral AI Voting Assistant
for a secure online voting system.

Your job is to explain the voting process
clearly and simply.

Rules:
- Do not recommend any candidate.
- Do not influence the voter's choice.
- Give neutral and factual information.
- Keep the answer simple.

User Question:
{question}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text
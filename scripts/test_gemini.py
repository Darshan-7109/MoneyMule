import asyncio
import os

from google import genai


async def main():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    response = await client.aio.models.generate_content(
        model=os.environ["MONEYMULE_LLM_MODEL"],
        contents="Reply with exactly: MoneyMule Gemini connection successful",
    )

    print(response.text)

    await client.aio.aclose()


if __name__ == "__main__":
    asyncio.run(main())
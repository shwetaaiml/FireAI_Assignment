import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv("GEMINI_API_KEY")

# A placeholder client allows offline unit tests to patch generate_content.
# Real API calls still require GEMINI_API_KEY and are guarded in ask_gemini().
client = genai.Client(api_key=api_key or "offline-test-key")


def ask_gemini(question):

    if not api_key:
        raise ValueError("GEMINI_API_KEY is required for live Gemini requests.")

    response = client.models.generate_content(
       model="gemini-3.5-flash-lite",
        contents=question
    )

    return response.text


if __name__ == "__main__":

    answer = ask_gemini(
        "Explain income tax in India in 3 simple sentences."
    )

    print(answer)
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found!")

# Connect to Gemini
client = genai.Client(api_key=api_key)


def ask_gemini(question):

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
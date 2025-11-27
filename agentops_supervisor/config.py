import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Google / API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    if GEMINI_API_KEY is None or GEMINI_API_KEY.strip() == "":
        raise ValueError("GEMINI_API_KEY is not set. Please add it to your .env file.")
    
    # Future config fields:
    GCP_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")
    GCP_REGION = os.getenv("GCP_REGION", "us-central1")

config = Config()

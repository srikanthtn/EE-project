"""Configuration settings for pharmacy fraud detection"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys and Credentials
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_REGION = os.getenv('AWS_REGION')
BEDROCK_MODEL_ID = os.getenv('BEDROCK_MODEL_ID')
S3_BUCKET = os.getenv('S3_BUCKET')
S3_KEY = os.getenv('S3_KEY')
GCP_API_KEY = os.getenv('GCP_API_KEY')

# Web scraping settings
DUCKDUCKGO_HTML = "https://html.duckduckgo.com/html"
HEADLESS_WAIT = 0.5
PHARMACY_LINK_LIMIT = 15
PBM_LINK_LIMIT = 5
REQUEST_TIMEOUT = 12
SEARCH_RESULTS_TO_FETCH = 8

DEFAULT_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
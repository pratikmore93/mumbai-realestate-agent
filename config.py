import os
from dotenv import load_dotenv
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
NOBROKER_EMAIL = os.getenv("NOBROKER_EMAIL")
NOBROKER_PASS  = os.getenv("NOBROKER_PASS")
HOUSING_EMAIL  = os.getenv("HOUSING_EMAIL")
HOUSING_PASS   = os.getenv("HOUSING_PASS")

MUMBAI_AREAS = [
    "Powai", "Andheri West", "Bandra West",
    "Thane West", "Navi Mumbai", "Chembur",
    "Worli", "Kandivali", "Borivali",
    "Vikhroli", "Mulund", "Goregaon"
]

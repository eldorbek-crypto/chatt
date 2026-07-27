import os
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "8718645951:AAFBI3UzrNPFSpLDr7PpZqm86CozyzSMpOs")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "fihole").replace("@", "").strip().lower()
SMM_API_URL = os.getenv("SMM_API_URL", "https://justanotherpanel.com/api/v2")
SMM_API_KEY = os.getenv("SMM_API_KEY", "")
COIN_SYMBOL = os.getenv("COIN_SYMBOL", "UZS")

DB_PATH = "smm_panel.db"

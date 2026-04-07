"""
msAlgoBot - Configuration Settings
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Active broker: "fyers" | "zerodha" | "upstox"
ACTIVE_BROKER = os.getenv("ACTIVE_BROKER", "fyers")

# Trading mode
PAPER_TRADE = os.getenv("PAPER_TRADE", "true").lower() == "true"

# Fyers config
FYERS_CLIENT_ID = os.getenv("FYERS_CLIENT_ID", "")
FYERS_SECRET_KEY = os.getenv("FYERS_SECRET_KEY", "")
FYERS_REDIRECT_URI = os.getenv("FYERS_REDIRECT_URI", "https://127.0.0.1")
FYERS_TOTP_SECRET = os.getenv("FYERS_TOTP_SECRET", "")
FYERS_PIN = os.getenv("FYERS_PIN", "")
FYERS_USERNAME = os.getenv("FYERS_USERNAME", "")

# Zerodha config
ZERODHA_API_KEY = os.getenv("ZERODHA_API_KEY", "")
ZERODHA_API_SECRET = os.getenv("ZERODHA_API_SECRET", "")
ZERODHA_TOTP_SECRET = os.getenv("ZERODHA_TOTP_SECRET", "")
ZERODHA_USER_ID = os.getenv("ZERODHA_USER_ID", "")
ZERODHA_PASSWORD = os.getenv("ZERODHA_PASSWORD", "")
ZERODHA_PIN = os.getenv("ZERODHA_PIN", "")

# Upstox config
UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "")
UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "")
UPSTOX_REDIRECT_URI = os.getenv("UPSTOX_REDIRECT_URI", "https://127.0.0.1")

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")

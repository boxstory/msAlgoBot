"""
msAlgoBot - Main entry point
Indian Stock Market Algo Trading Bot

Usage:
    python main.py auth          # Generate login URL & authenticate
    python main.py auth CODE     # Exchange auth code for token
    python main.py profile       # Test connection - show profile
    python main.py quote SYMBOL  # Get live quote (e.g., NSE:NIFTY50-INDEX)
    python main.py run           # Run strategy (coming soon)
    python main.py paperclip     # Start Paperclip AI heartbeat server
"""
import sys

from config.settings import ACTIVE_BROKER, PAPER_TRADE
from utils.logger import setup_logger

logger = setup_logger()


def get_broker():
    """Initialize the active broker."""
    if ACTIVE_BROKER == "fyers":
        from brokers.fyers_broker import FyersBroker
        return FyersBroker()
    else:
        logger.error(f"Broker '{ACTIVE_BROKER}' not yet implemented")
        sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1].lower()
    broker = get_broker()

    if command == "auth":
        if len(sys.argv) > 2:
            auth_code = sys.argv[2]
            success = broker.authenticate(auth_code)
            if success:
                print("Authentication successful!")
                profile = broker.get_profile()
                print(f"Logged in as: {profile}")
        else:
            broker.authenticate()

    elif command == "profile":
        print("Profile requires authentication first.")
        print("Run: python main.py auth")

    elif command == "quote":
        if len(sys.argv) < 3:
            print("Usage: python main.py quote NSE:SBIN-EQ")
            return
        symbol = sys.argv[2]
        print(f"Quote requires authentication first.")
        print(f"Symbol requested: {symbol}")

    elif command == "run":
        mode = "PAPER" if PAPER_TRADE else "LIVE"
        logger.info(f"Starting msAlgoBot in {mode} mode with {ACTIVE_BROKER}")
        print(f"Strategy runner coming soon... (Mode: {mode})")

    elif command == "paperclip":
        from paperclip.heartbeat_server import start_heartbeat_server
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8089
        mode = "PAPER" if PAPER_TRADE else "LIVE"
        logger.info(f"Starting Paperclip agent server ({mode} mode)")
        print(f"msAlgoBot Paperclip Agent")
        print(f"  Mode:   {mode}")
        print(f"  Broker: {ACTIVE_BROKER}")
        print(f"  Port:   {port}")
        print(f"\nRegister in Paperclip as HTTP agent: http://localhost:{port}")
        print(f"Heartbeat endpoint: POST http://localhost:{port}/heartbeat")
        print(f"\nPress Ctrl+C to stop.\n")
        start_heartbeat_server(port=port, broker=broker, strategy=None)

    else:
        print(f"Unknown command: {command}")
        print(__doc__)


if __name__ == "__main__":
    main()

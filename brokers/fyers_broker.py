"""
Fyers broker integration.
Free API - recommended to start with.
"""
import logging
from fyers_apiv3 import fyersModel

from brokers.base import BaseBroker
from config.settings import (
    FYERS_CLIENT_ID,
    FYERS_SECRET_KEY,
    FYERS_REDIRECT_URI,
)

logger = logging.getLogger(__name__)


class FyersBroker(BaseBroker):
    def __init__(self):
        self.client_id = FYERS_CLIENT_ID
        self.secret_key = FYERS_SECRET_KEY
        self.redirect_uri = FYERS_REDIRECT_URI
        self.access_token = None
        self.fyers = None

    def generate_auth_url(self) -> str:
        """Generate the login URL. Open in browser to get auth_code."""
        session = fyersModel.SessionModel(
            client_id=self.client_id,
            secret_key=self.secret_key,
            redirect_uri=self.redirect_uri,
            response_type="code",
            grant_type="authorization_code",
        )
        return session.generate_authcode()

    def authenticate(self, auth_code: str = None) -> bool:
        """
        Exchange auth_code for access_token.
        If auth_code is None, prints the auth URL for manual login.
        """
        if not auth_code:
            url = self.generate_auth_url()
            logger.info(f"Open this URL to login:\n{url}")
            print(f"\n🔗 Open this URL in browser:\n{url}")
            print("\nAfter login, copy the 'auth_code' from redirect URL and pass it.")
            return False

        session = fyersModel.SessionModel(
            client_id=self.client_id,
            secret_key=self.secret_key,
            redirect_uri=self.redirect_uri,
            response_type="code",
            grant_type="authorization_code",
        )
        session.set_token(auth_code)
        response = session.generate_token()

        if "access_token" in response:
            self.access_token = response["access_token"]
            self.fyers = fyersModel.FyersModel(
                client_id=self.client_id,
                token=self.access_token,
                log_path="",
            )
            logger.info("Fyers authentication successful")
            return True
        else:
            logger.error(f"Fyers auth failed: {response}")
            return False

    def get_profile(self) -> dict:
        return self.fyers.get_profile()

    def get_quote(self, symbol: str) -> dict:
        data = {"symbols": symbol}
        return self.fyers.quotes(data)

    def place_order(self, symbol: str, side: str, qty: int, order_type: str = "MARKET", price: float = 0) -> dict:
        side_map = {"BUY": 1, "SELL": -1}
        type_map = {"MARKET": 2, "LIMIT": 1}

        order_data = {
            "symbol": symbol,
            "qty": qty,
            "type": type_map.get(order_type, 2),
            "side": side_map.get(side.upper(), 1),
            "productType": "INTRADAY",
            "limitPrice": price if order_type == "LIMIT" else 0,
            "stopPrice": 0,
            "validity": "DAY",
            "disclosedQty": 0,
            "offlineOrder": False,
        }
        logger.info(f"Placing order: {order_data}")
        return self.fyers.place_order(order_data)

    def cancel_order(self, order_id: str) -> dict:
        return self.fyers.cancel_order({"id": order_id})

    def get_positions(self) -> list:
        response = self.fyers.positions()
        return response.get("netPositions", [])

    def get_orders(self) -> list:
        response = self.fyers.orderbook()
        return response.get("orderBook", [])

    def get_historical_data(self, symbol: str, resolution: str, from_date: str, to_date: str) -> list:
        data = {
            "symbol": symbol,
            "resolution": resolution,
            "date_format": "1",
            "range_from": from_date,
            "range_to": to_date,
            "cont_flag": "1",
        }
        response = self.fyers.history(data)
        return response.get("candles", [])

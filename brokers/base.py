"""
Base broker interface - all brokers implement this.
"""
from abc import ABC, abstractmethod


class BaseBroker(ABC):
    """Common interface for all broker integrations."""

    @abstractmethod
    def authenticate(self) -> bool:
        """Login and get access token. Returns True on success."""
        pass

    @abstractmethod
    def get_profile(self) -> dict:
        """Get user profile to verify connection."""
        pass

    @abstractmethod
    def get_quote(self, symbol: str) -> dict:
        """Get live quote for a symbol."""
        pass

    @abstractmethod
    def place_order(self, symbol: str, side: str, qty: int, order_type: str = "MARKET", price: float = 0) -> dict:
        """Place an order. side = 'BUY' or 'SELL'."""
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> dict:
        """Cancel a pending order."""
        pass

    @abstractmethod
    def get_positions(self) -> list:
        """Get current open positions."""
        pass

    @abstractmethod
    def get_orders(self) -> list:
        """Get today's order book."""
        pass

    @abstractmethod
    def get_historical_data(self, symbol: str, resolution: str, from_date: str, to_date: str) -> list:
        """Get historical candle data."""
        pass

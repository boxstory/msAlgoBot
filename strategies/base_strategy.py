"""
Base strategy interface - all strategies implement this.
"""
from abc import ABC, abstractmethod


class BaseStrategy(ABC):
    """Common interface for all trading strategies."""

    def __init__(self, broker):
        self.broker = broker
        self.positions = []

    @abstractmethod
    def generate_signal(self, data: dict) -> str:
        """
        Analyze data and return signal.
        Returns: 'BUY', 'SELL', or 'HOLD'
        """
        pass

    @abstractmethod
    def get_symbols(self) -> list:
        """Return list of symbols this strategy watches."""
        pass

    def execute(self, data: dict) -> dict:
        """Generate signal and log it. Override for live execution."""
        signal = self.generate_signal(data)
        return {
            "strategy": self.__class__.__name__,
            "signal": signal,
            "data": data,
        }

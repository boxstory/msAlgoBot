"""
Bulk/Block Deal & Big Trader Portfolio Watcher Agent

Monitors:
- NSE/BSE bulk deals and block deals
- Major investor (whale) portfolio changes via SEBI filings
- Insider trading (promoter buy/sell)
- FII/DII daily activity
- Mutual fund portfolio changes

Reports findings to CEO agent with actionable signals.
"""
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)


# ─── Tracked Big Investors / Whales ─────────────────────────────

TRACKED_INVESTORS = {
    "rakesh_jhunjhunwala_estate": {
        "name": "Rare Enterprises (Jhunjhunwala Estate)",
        "type": "ace_investor",
        "known_holdings": ["TITAN", "TATACOMM", "STAR", "CRISIL", "EIDPARRY"],
    },
    "radhakishan_damani": {
        "name": "Radhakishan S Damani",
        "type": "ace_investor",
        "known_holdings": ["DMART", "VSTTILLERS", "INDIACEM", "MANGCHEFER"],
    },
    "dolly_khanna": {
        "name": "Dolly Khanna",
        "type": "ace_investor",
        "known_holdings": [],  # Dynamic - changes quarterly
    },
    "vijay_kedia": {
        "name": "Vijay Kedia",
        "type": "ace_investor",
        "known_holdings": ["VAIBHAVGBL", "SUDARSCHEM", "ELECON"],
    },
    "ashish_kacholia": {
        "name": "Ashish Kacholia",
        "type": "ace_investor",
        "known_holdings": [],
    },
    "mukul_agrawal": {
        "name": "Mukul Mahavir Prasad Agrawal",
        "type": "ace_investor",
        "known_holdings": [],
    },
    "drhp_anchor_investors": {
        "name": "Anchor Investors in recent IPOs",
        "type": "institutional",
        "known_holdings": [],
    },
}

# Sources to scrape for big deal data
DATA_SOURCES = {
    "nse_bulk_deals": {
        "description": "NSE bulk deal data (daily)",
        "method": "nse_api",
    },
    "nse_block_deals": {
        "description": "NSE block deal data (daily)",
        "method": "nse_api",
    },
    "bse_bulk_deals": {
        "description": "BSE bulk deal data (daily)",
        "method": "bse_api",
    },
    "insider_trading": {
        "description": "SEBI SAST disclosures - promoter/insider buy/sell",
        "method": "nse_api",
    },
    "shareholding_pattern": {
        "description": "Quarterly shareholding pattern (promoter, FII, DII, public)",
        "method": "nse_api",
    },
    "fii_dii_daily": {
        "description": "Daily FII/DII cash market activity",
        "method": "nse_api",
    },
    "mf_monthly_portfolio": {
        "description": "Mutual fund monthly portfolio disclosure",
        "method": "amfi_api",
    },
}


class BulkDealWatcher:
    """
    Watches bulk deals, block deals, insider trades, and whale portfolios.
    Reports actionable intelligence to the CEO agent.
    """

    def __init__(self):
        self.deal_history = []
        self.alerts = []

    def fetch_bulk_deals(self) -> list:
        """Fetch today's bulk deals from NSE."""
        deals = []
        try:
            from nse import NSE
            with NSE(download_folder="/tmp") as nse:
                # Bulk deals
                bulk = nse.bulkDeals()
                if bulk and isinstance(bulk, list):
                    for deal in bulk:
                        parsed = {
                            "type": "BULK_DEAL",
                            "symbol": deal.get("symbol", ""),
                            "client": deal.get("clientName", ""),
                            "trade_type": deal.get("buySell", ""),  # Buy/Sell
                            "quantity": deal.get("quantity", 0),
                            "price": deal.get("avgPrice", 0),
                            "date": deal.get("dealDate", ""),
                            "is_whale": self._is_tracked_investor(deal.get("clientName", "")),
                        }
                        deals.append(parsed)
                        if parsed["is_whale"]:
                            self._create_alert("WHALE_BULK_DEAL", parsed)
        except ImportError:
            logger.debug("NSE library not installed")
        except Exception as e:
            logger.warning(f"Failed to fetch bulk deals: {e}")

        return deals

    def fetch_block_deals(self) -> list:
        """Fetch today's block deals from NSE."""
        deals = []
        try:
            from nse import NSE
            with NSE(download_folder="/tmp") as nse:
                block = nse.blockDeals()
                if block and isinstance(block, list):
                    for deal in block:
                        parsed = {
                            "type": "BLOCK_DEAL",
                            "symbol": deal.get("symbol", ""),
                            "client": deal.get("clientName", ""),
                            "trade_type": deal.get("buySell", ""),
                            "quantity": deal.get("quantity", 0),
                            "price": deal.get("avgPrice", 0),
                            "date": deal.get("dealDate", ""),
                            "is_whale": self._is_tracked_investor(deal.get("clientName", "")),
                        }
                        deals.append(parsed)
                        if parsed["is_whale"]:
                            self._create_alert("WHALE_BLOCK_DEAL", parsed)
        except ImportError:
            logger.debug("NSE library not installed")
        except Exception as e:
            logger.warning(f"Failed to fetch block deals: {e}")

        return deals

    def fetch_insider_trades(self) -> list:
        """Fetch insider/promoter trading from NSE SAST data."""
        trades = []
        try:
            from nse import NSE
            with NSE(download_folder="/tmp") as nse:
                insider = nse.insiderTrading()
                if insider and isinstance(insider, list):
                    for trade in insider[:30]:
                        parsed = {
                            "type": "INSIDER_TRADE",
                            "symbol": trade.get("symbol", ""),
                            "person": trade.get("acqName", ""),
                            "category": trade.get("personCategory", ""),
                            "trade_type": trade.get("secAcq", ""),
                            "quantity": trade.get("secVal", 0),
                            "date": trade.get("acquisitionFromDate", ""),
                        }
                        trades.append(parsed)

                        # Alert if promoter buying > threshold
                        if "promoter" in parsed["category"].lower() and "buy" in str(parsed["trade_type"]).lower():
                            self._create_alert("PROMOTER_BUYING", parsed)
        except ImportError:
            logger.debug("NSE library not installed")
        except Exception as e:
            logger.warning(f"Failed to fetch insider trades: {e}")

        return trades

    def fetch_fii_dii_data(self) -> dict:
        """Fetch daily FII/DII activity."""
        data = {}
        try:
            from nse import NSE
            with NSE(download_folder="/tmp") as nse:
                fii_dii = nse.fiiDiiActivity()
                if fii_dii:
                    data = {
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "fii": fii_dii.get("fii", {}),
                        "dii": fii_dii.get("dii", {}),
                    }

                    # Calculate net
                    fii_net = float(data.get("fii", {}).get("netValue", 0))
                    dii_net = float(data.get("dii", {}).get("netValue", 0))

                    data["fii_net_crores"] = fii_net
                    data["dii_net_crores"] = dii_net
                    data["signal"] = "BEARISH" if fii_net < -1000 else "BULLISH" if fii_net > 1000 else "NEUTRAL"

                    if abs(fii_net) > 2000:
                        self._create_alert("HEAVY_FII_ACTIVITY", {
                            "fii_net": fii_net,
                            "dii_net": dii_net,
                            "signal": data["signal"],
                        })
        except ImportError:
            logger.debug("NSE library not installed")
        except Exception as e:
            logger.warning(f"Failed to fetch FII/DII data: {e}")

        return data

    def _is_tracked_investor(self, client_name: str) -> bool:
        """Check if a client name matches a tracked whale investor."""
        if not client_name:
            return False
        name_lower = client_name.lower()
        for investor in TRACKED_INVESTORS.values():
            investor_name = investor["name"].lower()
            # Partial match - investor names in bulk deals can be slightly different
            name_parts = investor_name.split()
            if any(part in name_lower for part in name_parts if len(part) > 3):
                return True
        return False

    def _create_alert(self, alert_type: str, data: dict):
        """Create a high-priority alert for the CEO."""
        alert = {
            "alert_type": alert_type,
            "priority": "HIGH",
            "data": data,
            "timestamp": datetime.now().isoformat(),
        }
        self.alerts.append(alert)
        logger.warning(f"ALERT [{alert_type}]: {data}")

    def scan(self) -> dict:
        """
        Full scan of all deal activity.
        Called by Paperclip heartbeat.
        Returns report for CEO agent.
        """
        logger.info("Scanning bulk/block deals and whale activity...")

        bulk_deals = self.fetch_bulk_deals()
        block_deals = self.fetch_block_deals()
        insider_trades = self.fetch_insider_trades()
        fii_dii = self.fetch_fii_dii_data()

        # Separate whale deals
        whale_deals = [d for d in (bulk_deals + block_deals) if d.get("is_whale")]

        report = {
            "scan_time": datetime.now().isoformat(),
            "summary": {
                "bulk_deals_count": len(bulk_deals),
                "block_deals_count": len(block_deals),
                "insider_trades_count": len(insider_trades),
                "whale_deals_found": len(whale_deals),
                "alerts_generated": len(self.alerts),
            },
            "whale_activity": whale_deals,
            "insider_buys": [t for t in insider_trades
                            if "buy" in str(t.get("trade_type", "")).lower()],
            "insider_sells": [t for t in insider_trades
                             if "sell" in str(t.get("trade_type", "")).lower()],
            "fii_dii": fii_dii,
            "alerts": self.alerts,
            "top_bulk_deals": sorted(bulk_deals, key=lambda x: x.get("quantity", 0), reverse=True)[:10],
        }

        # Clear alerts after reporting
        reported_alerts = self.alerts.copy()
        self.alerts = []

        logger.info(
            f"Deal scan complete: {len(bulk_deals)} bulk | {len(block_deals)} block | "
            f"{len(whale_deals)} whale | {len(insider_trades)} insider | "
            f"FII net: {fii_dii.get('fii_net_crores', 'N/A')} Cr"
        )

        return report

    def get_tracked_investors(self) -> dict:
        """Return the list of tracked whale investors."""
        return TRACKED_INVESTORS

    def heartbeat_response(self, goal: dict) -> dict:
        """Handle Paperclip heartbeat."""
        goal_desc = goal.get("description", "").lower()

        if "fii" in goal_desc or "dii" in goal_desc:
            return self.fetch_fii_dii_data()

        if "insider" in goal_desc:
            return {"insider_trades": self.fetch_insider_trades()}

        if "whale" in goal_desc or "investor" in goal_desc:
            return {
                "tracked_investors": self.get_tracked_investors(),
                "whale_deals_today": [d for d in self.fetch_bulk_deals() if d.get("is_whale")],
            }

        # Default: full scan
        return self.scan()

"""
Paperclip AI Heartbeat Server

Exposes an HTTP endpoint so Paperclip can orchestrate this trading bot
as an agent employee. On each heartbeat, the bot checks for pending tasks
(signals, orders, risk checks) and reports status back.

Paperclip sends POST /heartbeat with goal context.
Bot responds with status, actions taken, and any escalations.
"""
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

from config.settings import PAPER_TRADE

logger = logging.getLogger(__name__)

# Agent state persists across heartbeats
agent_state = {
    "status": "idle",
    "last_heartbeat": None,
    "trades_today": 0,
    "pnl_today": 0.0,
    "open_positions": [],
    "errors": [],
}


class HeartbeatHandler(BaseHTTPRequestHandler):
    """Handles Paperclip heartbeat requests."""

    broker = None
    strategy = None

    def do_POST(self):
        if self.path == "/heartbeat":
            self._handle_heartbeat()
        elif self.path == "/task":
            self._handle_task()
        elif self.path == "/agents/news/scan":
            self._handle_news_scan()
        elif self.path == "/agents/strategy/recommend":
            self._handle_strategy_recommend()
        elif self.path == "/agents/deals/scan":
            self._handle_deals_scan()
        elif self.path == "/shutdown":
            self._handle_shutdown()
        else:
            self._respond(404, {"error": "Not found"})

    def do_GET(self):
        if self.path == "/health":
            self._respond(200, {
                "agent": "msAlgoBot",
                "status": agent_state["status"],
                "mode": "PAPER" if PAPER_TRADE else "LIVE",
                "last_heartbeat": agent_state["last_heartbeat"],
                "uptime": True,
                "agents": ["trader", "news_watcher", "strategy_researcher", "bulk_deal_watcher"],
            })
        elif self.path == "/status":
            self._respond(200, agent_state)
        elif self.path == "/agents":
            self._respond(200, {
                "agents": [
                    {"name": "trader", "type": "http", "status": agent_state["status"]},
                    {"name": "news_watcher", "type": "http", "endpoint": "/agents/news/scan"},
                    {"name": "strategy_researcher", "type": "http", "endpoint": "/agents/strategy/recommend"},
                    {"name": "bulk_deal_watcher", "type": "http", "endpoint": "/agents/deals/scan"},
                ],
            })
        else:
            self._respond(404, {"error": "Not found"})

    def _handle_heartbeat(self):
        """
        Paperclip heartbeat handler.
        Receives goal context, checks for work, reports back.
        """
        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}

        goal = body.get("goal", {})
        goal_description = goal.get("description", "No goal provided")

        logger.info(f"Heartbeat received | Goal: {goal_description}")
        agent_state["last_heartbeat"] = datetime.now().isoformat()
        agent_state["status"] = "processing"

        # Determine what work to do based on goal context
        actions_taken = []
        escalations = []

        try:
            # Check market hours (9:15 AM - 3:30 PM IST)
            now = datetime.now()
            market_open = now.replace(hour=9, minute=15, second=0)
            market_close = now.replace(hour=15, minute=30, second=0)
            is_market_hours = market_open <= now <= market_close

            if is_market_hours and self.strategy:
                # Run strategy signal check
                symbols = self.strategy.get_symbols()
                for symbol in symbols:
                    if self.broker:
                        quote = self.broker.get_quote(symbol)
                        result = self.strategy.execute(quote)
                        signal = result.get("signal", "HOLD")

                        if signal != "HOLD":
                            actions_taken.append({
                                "type": "signal",
                                "symbol": symbol,
                                "signal": signal,
                                "paper_trade": PAPER_TRADE,
                            })
                            logger.info(f"Signal: {signal} on {symbol}")
            elif not is_market_hours:
                actions_taken.append({
                    "type": "info",
                    "message": "Outside market hours. No action taken.",
                })

        except Exception as e:
            error_msg = f"Error during heartbeat processing: {str(e)}"
            logger.error(error_msg)
            agent_state["errors"].append({
                "time": datetime.now().isoformat(),
                "error": error_msg,
            })
            escalations.append({
                "type": "error",
                "message": error_msg,
                "severity": "high",
            })

        agent_state["status"] = "idle"

        response = {
            "agent": "msAlgoBot",
            "status": "ok",
            "mode": "PAPER" if PAPER_TRADE else "LIVE",
            "actions_taken": actions_taken,
            "escalations": escalations,
            "state": {
                "trades_today": agent_state["trades_today"],
                "pnl_today": agent_state["pnl_today"],
                "open_positions": len(agent_state["open_positions"]),
            },
        }

        self._respond(200, response)

    def _handle_task(self):
        """Handle a specific task assignment from Paperclip."""
        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}

        task_type = body.get("type", "unknown")
        logger.info(f"Task received: {task_type}")

        result = {"status": "completed", "task": task_type}

        if task_type == "fetch_quote":
            symbol = body.get("symbol", "NSE:NIFTY50-INDEX")
            if self.broker:
                result["data"] = self.broker.get_quote(symbol)
            else:
                result["status"] = "error"
                result["message"] = "Broker not authenticated"

        elif task_type == "get_positions":
            if self.broker:
                result["data"] = self.broker.get_positions()
            else:
                result["status"] = "error"
                result["message"] = "Broker not authenticated"

        elif task_type == "get_pnl":
            result["data"] = {
                "pnl_today": agent_state["pnl_today"],
                "trades_today": agent_state["trades_today"],
            }

        elif task_type == "pause_trading":
            agent_state["status"] = "paused"
            result["message"] = "Trading paused by manager"

        elif task_type == "resume_trading":
            agent_state["status"] = "idle"
            result["message"] = "Trading resumed"

        else:
            result["status"] = "unknown_task"
            result["message"] = f"Task type '{task_type}' not recognized"

        self._respond(200, result)

    def _handle_news_scan(self):
        """Trigger news watcher scan."""
        from agents.news_watcher import NewsWatcher
        watcher = NewsWatcher()
        result = watcher.scan()
        self._respond(200, result)

    def _handle_strategy_recommend(self):
        """Trigger strategy researcher."""
        from agents.strategy_researcher import StrategyResearcher
        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}

        researcher = StrategyResearcher()
        if body.get("action") == "recommend":
            result = researcher.recommend_strategy(
                market_condition=body.get("market_condition", "unknown"),
                capital=body.get("capital", 100000),
                experience=body.get("experience", "beginner"),
            )
        elif body.get("action") == "evaluate":
            result = researcher.evaluate_indicator(body.get("indicator", "rsi"))
        else:
            result = researcher.heartbeat_response(body.get("goal", {}))
        self._respond(200, result)

    def _handle_deals_scan(self):
        """Trigger bulk/block deal watcher scan."""
        from agents.bulk_deal_watcher import BulkDealWatcher
        watcher = BulkDealWatcher()
        result = watcher.scan()
        self._respond(200, result)

    def _handle_shutdown(self):
        """Graceful shutdown requested by Paperclip."""
        logger.info("Shutdown requested by Paperclip")
        agent_state["status"] = "shutting_down"
        self._respond(200, {"status": "shutting_down"})

    def _respond(self, status_code: int, data: dict):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        """Suppress default HTTP logging, use our logger instead."""
        logger.debug(f"HTTP: {args[0]}")


def start_heartbeat_server(host: str = "0.0.0.0", port: int = 8089, broker=None, strategy=None):
    """
    Start the heartbeat server for Paperclip integration.

    Args:
        host: Bind address
        port: Port number (default 8089)
        broker: Authenticated broker instance
        strategy: Active strategy instance
    """
    HeartbeatHandler.broker = broker
    HeartbeatHandler.strategy = strategy

    server = HTTPServer((host, port), HeartbeatHandler)
    logger.info(f"Paperclip heartbeat server running on http://{host}:{port}")
    logger.info(f"  Health check: GET /health")
    logger.info(f"  Status:       GET /status")
    logger.info(f"  Heartbeat:    POST /heartbeat")
    logger.info(f"  Task:         POST /task")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Heartbeat server stopped")
        server.server_close()

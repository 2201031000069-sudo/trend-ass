from app.services.upstox import UpstoxClient
from app.services.technical_analysis import TechnicalAnalysis
from app.services.risk_manager import RiskManager
from app.services.alert_service import AlertService
from app.services.portfolio_service import PortfolioService

upstox_client = UpstoxClient()
technical_analysis = TechnicalAnalysis()
risk_manager = RiskManager()
alert_service = AlertService()
portfolio_service = PortfolioService()

__all__ = [
    "upstox_client",
    "technical_analysis",
    "risk_manager",
    "alert_service",
    "portfolio_service",
    "UpstoxClient",
    "TechnicalAnalysis",
    "RiskManager",
    "AlertService",
    "PortfolioService",
]

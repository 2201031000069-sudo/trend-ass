import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db
from app.core.security import get_current_active_user
from app.models.portfolio import Portfolio, Position, Trade, TradeType
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioResponse,
    PortfolioUpdate,
    PositionResponse,
)

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.post("", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    payload: PortfolioCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Portfolio:
    portfolio = Portfolio(
        user_id=current_user["id"],
        name=payload.name,
    )
    db.add(portfolio)
    await db.flush()
    await db.refresh(portfolio, ["positions"])
    return portfolio


@router.get("", response_model=list[PortfolioResponse])
async def list_portfolios(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[Portfolio]:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.user_id == current_user["id"])
        .options(selectinload(Portfolio.positions))
        .order_by(Portfolio.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Portfolio:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
        .options(selectinload(Portfolio.positions))
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    return portfolio


@router.put("/{portfolio_id}", response_model=PortfolioResponse)
async def update_portfolio(
    portfolio_id: str,
    payload: PortfolioUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Portfolio:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    if payload.name is not None:
        portfolio.name = payload.name

    await db.refresh(portfolio, ["positions"])
    return portfolio


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_portfolio(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    await db.delete(portfolio)


@router.post("/{portfolio_id}/positions", response_model=PositionResponse, status_code=status.HTTP_201_CREATED)
async def add_position(
    portfolio_id: str,
    payload: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Position:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    symbol = payload.get("symbol", "").upper()
    quantity = payload.get("quantity", 0)
    avg_price = payload.get("avg_price", 0.0)

    existing = await db.execute(
        select(Position).where(
            Position.portfolio_id == portfolio_id,
            Position.symbol == symbol,
        )
    )
    existing_pos = existing.scalar_one_or_none()
    if existing_pos:
        total_qty = existing_pos.quantity + quantity
        total_cost = (existing_pos.avg_price * existing_pos.quantity) + (avg_price * quantity)
        existing_pos.quantity = total_qty
        existing_pos.avg_price = total_cost / total_qty if total_qty else 0
        return existing_pos

    position = Position(
        portfolio_id=portfolio_id,
        symbol=symbol,
        quantity=quantity,
        avg_price=avg_price,
        current_price=avg_price,
    )
    db.add(position)
    await db.flush()

    portfolio.total_invested += quantity * avg_price
    portfolio.current_value += quantity * avg_price

    return position


@router.patch("/{portfolio_id}/positions/{position_id}", response_model=PositionResponse)
async def update_position(
    portfolio_id: str,
    position_id: str,
    payload: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Position:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    pos_result = await db.execute(
        select(Position).where(
            Position.id == position_id,
            Position.portfolio_id == portfolio_id,
        )
    )
    position = pos_result.scalar_one_or_none()
    if not position:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Position not found")

    current_price = payload.get("current_price")
    if current_price is not None:
        position.current_price = current_price
        position.pnl = (current_price - position.avg_price) * position.quantity
        position.pnl_percentage = ((current_price - position.avg_price) / position.avg_price * 100) if position.avg_price else 0

    return position


@router.delete("/{portfolio_id}/positions/{position_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_position(
    portfolio_id: str,
    position_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    pos_result = await db.execute(
        select(Position).where(
            Position.id == position_id,
            Position.portfolio_id == portfolio_id,
        )
    )
    position = pos_result.scalar_one_or_none()
    if not position:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Position not found")

    portfolio.total_invested -= position.avg_price * position.quantity
    portfolio.current_value -= position.current_price * position.quantity

    await db.delete(position)


@router.get("/{portfolio_id}/analytics")
async def get_portfolio_analytics(
    portfolio_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> dict:
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == current_user["id"])
        .options(selectinload(Portfolio.positions), selectinload(Portfolio.trades))
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    total_pnl = portfolio.current_value - portfolio.total_invested
    total_return_pct = ((total_pnl / portfolio.total_invested) * 100) if portfolio.total_invested else 0

    trades_list = portfolio.trades if portfolio.trades else []
    winning_trades = [t for t in trades_list if t.trade_type == TradeType.SELL and t.price > 0]
    losing_trades = [t for t in trades_list if t.trade_type == TradeType.SELL and t.price <= 0]

    total_trades = len(trades_list)
    win_rate = (len(winning_trades) / total_trades * 100) if total_trades else 0

    gross_profit = sum(t.total for t in winning_trades) if winning_trades else 0
    gross_loss = sum(t.total for t in losing_trades) if losing_trades else 0
    profit_factor = (gross_profit / abs(gross_loss)) if gross_loss else float("inf")

    returns_list = []
    for t in trades_list:
        if t.trade_type == TradeType.SELL and t.price > 0 and t.quantity > 0:
            returns_list.append((t.price - (t.total / t.quantity)) / (t.total / t.quantity) if t.total else 0)

    avg_return = (sum(returns_list) / len(returns_list)) if returns_list else 0
    sharpe_ratio = 0.0
    if len(returns_list) > 1:
        mean_return = sum(returns_list) / len(returns_list)
        variance = sum((r - mean_return) ** 2 for r in returns_list) / len(returns_list)
        std_dev = math.sqrt(variance)
        sharpe_ratio = (mean_return / std_dev) * math.sqrt(252) if std_dev > 0 else 0

    cumulative_returns = []
    running = 1.0
    for r in returns_list:
        running *= (1 + r)
        cumulative_returns.append(running)

    peak = 1.0
    max_drawdown = 0.0
    for cr in cumulative_returns:
        if cr > peak:
            peak = cr
        dd = (peak - cr) / peak
        if dd > max_drawdown:
            max_drawdown = dd

    return {
        "total_invested": round(portfolio.total_invested, 2),
        "current_value": round(portfolio.current_value, 2),
        "total_pnl": round(total_pnl, 2),
        "total_return_pct": round(total_return_pct, 2),
        "win_rate": round(win_rate, 2),
        "avg_return": round(avg_return, 4),
        "profit_factor": round(profit_factor, 2) if profit_factor != float("inf") else None,
        "sharpe_ratio": round(sharpe_ratio, 4),
        "max_drawdown": round(max_drawdown * 100, 2),
        "total_trades": total_trades,
        "winning_trades": len(winning_trades),
        "losing_trades": len(losing_trades),
    }

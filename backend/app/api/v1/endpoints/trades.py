import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db
from app.core.security import get_current_active_user
from app.models.portfolio import Portfolio, Position, Trade, TradeType
from app.schemas.trade import TradeCreate, TradeListResponse, TradeResponse

router = APIRouter(prefix="/trades", tags=["trades"])


@router.post("", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
async def create_trade(
    payload: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Trade:
    portfolio_result = await db.execute(
        select(Portfolio).where(
            Portfolio.id == payload.portfolio_id,
            Portfolio.user_id == current_user["id"],
        )
    )
    portfolio = portfolio_result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")

    total = round(payload.quantity * payload.price, 2)

    trade = Trade(
        portfolio_id=payload.portfolio_id,
        user_id=current_user["id"],
        symbol=payload.symbol.upper(),
        trade_type=payload.trade_type,
        quantity=payload.quantity,
        price=payload.price,
        total=total,
        fees=payload.fees or 0.0,
        notes=payload.notes,
        trade_date=payload.trade_date or datetime.now(timezone.utc),
    )
    db.add(trade)

    position_result = await db.execute(
        select(Position).where(
            Position.portfolio_id == payload.portfolio_id,
            Position.symbol == payload.symbol.upper(),
        )
    )
    position = position_result.scalar_one_or_none()

    if payload.trade_type == TradeType.BUY:
        if position:
            total_qty = position.quantity + payload.quantity
            total_cost = (position.avg_price * position.quantity) + total
            position.quantity = total_qty
            position.avg_price = round(total_cost / total_qty, 2) if total_qty else 0
        else:
            position = Position(
                portfolio_id=payload.portfolio_id,
                symbol=payload.symbol.upper(),
                quantity=payload.quantity,
                avg_price=payload.price,
                current_price=payload.price,
            )
            db.add(position)

        portfolio.total_invested += total

    elif payload.trade_type == TradeType.SELL:
        if not position or position.quantity < payload.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient position quantity to sell",
            )

        realized_pnl = (payload.price - position.avg_price) * payload.quantity
        position.quantity -= payload.quantity
        if position.quantity == 0:
            await db.delete(position)

        portfolio.total_invested -= position.avg_price * payload.quantity if position.quantity > 0 else 0

    if position and position.quantity > 0:
        position.current_price = payload.price
        position.pnl = round((payload.price - position.avg_price) * position.quantity, 2)
        position.pnl_percentage = round(
            ((payload.price - position.avg_price) / position.avg_price * 100) if position.avg_price else 0,
            2,
        )

    portfolio.current_value = sum(
        pos.current_price * pos.quantity
        for pos in portfolio.positions if pos.quantity > 0
    ) if portfolio.positions else 0
    portfolio.pnl = round(portfolio.current_value - portfolio.total_invested, 2)

    await db.flush()
    return trade


@router.get("", response_model=TradeListResponse)
async def list_trades(
    symbol: str | None = Query(None),
    trade_type: TradeType | None = Query(None),
    from_date: datetime | None = Query(None, alias="from"),
    to_date: datetime | None = Query(None, alias="to"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> TradeListResponse:
    query = select(Trade).where(Trade.user_id == current_user["id"])

    if symbol:
        query = query.where(Trade.symbol == symbol.upper())
    if trade_type:
        query = query.where(Trade.trade_type == trade_type)
    if from_date:
        query = query.where(Trade.trade_date >= from_date)
    if to_date:
        query = query.where(Trade.trade_date <= to_date)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Trade.trade_date.desc()).offset(skip).limit(limit)
    result = await db.execute(query)

    return TradeListResponse(
        trades=[TradeResponse.model_validate(t) for t in result.scalars().all()],
        total=total,
    )


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Trade:
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id, Trade.user_id == current_user["id"])
    )
    trade = result.scalar_one_or_none()
    if not trade:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trade not found")
    return trade


@router.put("/{trade_id}", response_model=TradeResponse)
async def update_trade(
    trade_id: str,
    payload: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Trade:
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id, Trade.user_id == current_user["id"])
    )
    trade = result.scalar_one_or_none()
    if not trade:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trade not found")

    total = round(payload.quantity * payload.price, 2)

    trade.symbol = payload.symbol.upper()
    trade.trade_type = payload.trade_type
    trade.quantity = payload.quantity
    trade.price = payload.price
    trade.total = total
    trade.fees = payload.fees or 0.0
    trade.notes = payload.notes
    trade.trade_date = payload.trade_date or trade.trade_date

    return trade


@router.delete("/{trade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trade(
    trade_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id, Trade.user_id == current_user["id"])
    )
    trade = result.scalar_one_or_none()
    if not trade:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trade not found")
    await db.delete(trade)


@router.get("/analytics", response_model=dict)
async def get_trade_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> dict:
    result = await db.execute(
        select(Trade).where(Trade.user_id == current_user["id"]).order_by(Trade.trade_date)
    )
    trades = list(result.scalars().all())

    total_trades = len(trades)
    if total_trades == 0:
        return {
            "total_trades": 0,
            "win_rate": 0,
            "avg_return": 0,
            "profit_factor": 0,
            "sharpe_ratio": 0,
            "max_drawdown": 0,
            "total_pnl": 0,
            "total_fees": 0,
            "avg_trade_size": 0,
        }

    buys = [t for t in trades if t.trade_type == TradeType.BUY]
    sells = [t for t in trades if t.trade_type == TradeType.SELL]

    buy_cost = sum(t.total for t in buys)
    sell_revenue = sum(t.total for t in sells)
    total_pnl = sell_revenue - buy_cost
    total_fees = sum(t.fees or 0 for t in trades)
    avg_trade_size = sum(t.total for t in trades) / total_trades if total_trades else 0

    trade_returns = []
    for t in sells:
        if t.quantity > 0:
            avg_price = t.total / t.quantity
            matched_buy = next((b for b in buys if b.symbol == t.symbol), None)
            if matched_buy and matched_buy.quantity > 0:
                buy_avg = matched_buy.total / matched_buy.quantity
                ret = (avg_price - buy_avg) / buy_avg
                trade_returns.append(ret)

    winning = [r for r in trade_returns if r > 0]
    losing = [r for r in trade_returns if r < 0]
    win_rate = (len(winning) / len(trade_returns) * 100) if trade_returns else 0

    gross_profit = sum(
        t.total * (1 + r) - t.total
        for t, r in zip(sells[:len(trade_returns)], trade_returns) if r > 0
    ) if trade_returns else 0

    gross_loss = abs(sum(
        t.total * (1 + r) - t.total
        for t, r in zip(sells[:len(trade_returns)], trade_returns) if r < 0
    )) if trade_returns else 0

    profit_factor = (gross_profit / gross_loss) if gross_loss else (gross_profit if gross_profit > 0 else 0)

    avg_return = (sum(trade_returns) / len(trade_returns)) if trade_returns else 0

    sharpe_ratio = 0.0
    if len(trade_returns) > 1:
        mean_r = sum(trade_returns) / len(trade_returns)
        variance = sum((r - mean_r) ** 2 for r in trade_returns) / len(trade_returns)
        std_dev = math.sqrt(variance)
        sharpe_ratio = (mean_r / std_dev) * math.sqrt(252) if std_dev > 0 else 0

    cumulative = []
    running = 1.0
    for r in trade_returns:
        running *= (1 + r)
        cumulative.append(running)

    peak = 1.0
    max_drawdown = 0.0
    for cr in cumulative:
        if cr > peak:
            peak = cr
        dd = (peak - cr) / peak
        if dd > max_drawdown:
            max_drawdown = dd

    return {
        "total_trades": total_trades,
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate": round(win_rate, 2),
        "avg_return": round(avg_return, 4),
        "profit_factor": round(profit_factor, 2),
        "sharpe_ratio": round(sharpe_ratio, 4),
        "max_drawdown": round(max_drawdown * 100, 2),
        "total_pnl": round(total_pnl, 2),
        "total_fees": round(total_fees, 2),
        "avg_trade_size": round(avg_trade_size, 2),
    }

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_redis
from app.core.security import get_current_active_user
from app.models.alert import Alert, AlertCondition, AlertType
from app.schemas.alert import AlertCreate, AlertResponse, AlertUpdate

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    payload: AlertCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Alert:
    alert = Alert(
        user_id=current_user["id"],
        symbol=payload.symbol.upper(),
        alert_type=payload.alert_type,
        condition=payload.condition,
        value=payload.value,
        indicator_type=payload.indicator_type,
    )
    db.add(alert)
    await db.flush()
    return alert


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    is_active: bool | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[Alert]:
    query = select(Alert).where(Alert.user_id == current_user["id"])
    if is_active is not None:
        query = query.where(Alert.is_active == is_active)
    query = query.order_by(Alert.created_at.desc())

    result = await db.execute(query)
    return list(result.scalars().all())


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: str,
    payload: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Alert:
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == current_user["id"])
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(alert, field, value)

    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> None:
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == current_user["id"])
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    await db.delete(alert)


@router.post("/{alert_id}/toggle", response_model=AlertResponse)
async def toggle_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> Alert:
    result = await db.execute(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == current_user["id"])
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.is_active = not alert.is_active
    return alert


@router.get("/check", response_model=list[AlertResponse])
async def check_alerts(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
    redis=Depends(get_redis),
) -> list[AlertResponse]:
    from app.services.market_service import MarketService

    result = await db.execute(
        select(Alert).where(
            Alert.user_id == current_user["id"],
            Alert.is_active == True,
        )
    )
    alerts = list(result.scalars().all())
    if not alerts:
        return []

    market = MarketService(redis)
    triggered: list[AlertResponse] = []

    for alert in alerts:
        try:
            quote = await market.get_quote(alert.symbol)
        except Exception:
            continue

        current_price = quote.last_price
        should_trigger = False

        if alert.alert_type == AlertType.PRICE:
            if alert.condition == AlertCondition.ABOVE and current_price > alert.value:
                should_trigger = True
            elif alert.condition == AlertCondition.BELOW and current_price < alert.value:
                should_trigger = True

        if should_trigger:
            alert.triggered_at = datetime.now(timezone.utc)
            alert.is_active = False
            triggered.append(AlertResponse.model_validate(alert))

    return triggered

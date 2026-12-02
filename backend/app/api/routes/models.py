from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Checkpoint, ProductModel

router = APIRouter(prefix="/models", tags=["Models"])


class ModelRow(BaseModel):
    model_id: str
    model_name: str
    revision: str
    active: bool
    created_at: datetime
    checkpoint_count: int


@router.get("", response_model=list[ModelRow])
def list_models(db: Session = Depends(get_db)) -> list[ModelRow]:
    checkpoint_count = (
        select(func.count(Checkpoint.id))
        .where(Checkpoint.model_id == ProductModel.model_id)
        .correlate(ProductModel)
        .scalar_subquery()
    )
    return [
        ModelRow(
            model_id=model.model_id,
            model_name=model.model_name,
            revision=model.revision,
            active=model.active,
            created_at=model.created_at,
            checkpoint_count=count,
        )
        for model, count in db.execute(
            select(ProductModel, checkpoint_count)
            .where(ProductModel.model_id != "DEMO-HARNESS-001")
            .order_by(ProductModel.model_id)
        )
    ]

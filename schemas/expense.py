import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ExpenseBase(BaseModel):
    amount: Decimal = Field(gt=0)
    title: str = Field(min_length=1, max_length=255)
    category_id: uuid.UUID = Field(alias="categoryId")
    expense_date: date = Field(alias="expenseDate")

    model_config = ConfigDict(populate_by_name=True)


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(ExpenseBase):
    pass


class ExpenseResponse(ExpenseBase):
    id: uuid.UUID
    category_name: Optional[str] = Field(default=None, alias="categoryName")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

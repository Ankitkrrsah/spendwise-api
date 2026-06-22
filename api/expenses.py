import uuid
import psycopg2
from fastapi import APIRouter, Depends, HTTPException, status

from core.security import verify_token
from db.database import get_db
from schemas.expense import ExpenseCreate, ExpenseResponse, ExpenseUpdate

router = APIRouter(prefix="/expenses", tags=["Expenses"])


EXPENSE_FIELDS = """
    e.id,
    e.amount,
    e.title,
    e.category_id,
    e.expense_date,
    e.created_at,
    e.updated_at,
    c.name AS category_name
"""


def get_current_user_id(current_user: dict = Depends(verify_token)) -> str:
    return current_user["sub"]


def fetch_expense_by_id(cursor, expense_id: uuid.UUID, user_id: str):
    cursor.execute(
        f"""
        SELECT {EXPENSE_FIELDS}
        FROM expenses e
        LEFT JOIN categories c ON c.id = e.category_id
        WHERE e.id = %s AND e.user_id = %s;
        """,
        (str(expense_id), user_id),
    )
    return cursor.fetchone()


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(
    expense: ExpenseCreate,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO expenses (amount, title, category_id, expense_date, user_id)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    expense.amount,
                    expense.title,
                    str(expense.category_id),
                    expense.expense_date,
                    user_id,
                ),
            )
            expense_id = cursor.fetchone()["id"]
            new_expense = fetch_expense_by_id(cursor, expense_id, user_id)

        db.commit()
        return new_expense
    except psycopg2.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid categoryId")
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("", response_model=list[ExpenseResponse])
def get_expenses(
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {EXPENSE_FIELDS}
                FROM expenses e
                LEFT JOIN categories c ON c.id = e.category_id
                WHERE e.user_id = %s
                ORDER BY e.expense_date DESC, e.created_at DESC;
                """,
                (user_id,),
            )
            return cursor.fetchall()
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense(
    expense_id: uuid.UUID,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            expense = fetch_expense_by_id(cursor, expense_id, user_id)

        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")

        return expense
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/{expense_id}", response_model=ExpenseResponse)
def update_expense(
    expense_id: uuid.UUID,
    expense: ExpenseUpdate,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                UPDATE expenses
                SET amount = %s,
                    title = %s,
                    category_id = %s,
                    expense_date = %s,
                    updated_at = NOW()
                WHERE id = %s AND user_id = %s
                RETURNING id;
                """,
                (
                    expense.amount,
                    expense.title,
                    str(expense.category_id),
                    expense.expense_date,
                    str(expense_id),
                    user_id,
                ),
            )
            updated_expense = cursor.fetchone()

            if not updated_expense:
                raise HTTPException(status_code=404, detail="Expense not found")

            expense = fetch_expense_by_id(cursor, expense_id, user_id)

        db.commit()
        return expense
    except HTTPException:
        db.rollback()
        raise
    except psycopg2.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid categoryId")
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/{expense_id}")
def delete_expense(
    expense_id: uuid.UUID,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM expenses
                WHERE id = %s AND user_id = %s
                RETURNING id;
                """,
                (str(expense_id), user_id),
            )
            deleted_expense = cursor.fetchone()

            if not deleted_expense:
                raise HTTPException(status_code=404, detail="Expense not found")

        db.commit()
        return {"message": "Expense deleted successfully"}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")

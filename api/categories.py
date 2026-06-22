import uuid
import psycopg2
from fastapi import APIRouter, Depends, HTTPException, status

from core.security import verify_token
from db.database import get_db
from schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["Categories"])

CATEGORY_FIELDS = """
    id,
    name,
    description,
    created_at
"""

def get_current_user_id(current_user: dict = Depends(verify_token)) -> str:
    return current_user["sub"]

@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    category: CategoryCreate,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO categories (name, description, user_id)
                VALUES (%s, %s, %s)
                RETURNING id, name, description, created_at;
                """,
                (category.name, category.description, user_id)
            )
            new_category = cursor.fetchone()
        db.commit()
        return new_category
    except psycopg2.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Category creation failed")
    except Exception as e:
        db.rollback()
        print(f"Error creating category: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("", response_model=list[CategoryResponse])
def get_categories(
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            # Query categories for the user AND global categories (where user_id IS NULL)
            cursor.execute(
                f"""
                SELECT {CATEGORY_FIELDS}
                FROM categories
                WHERE user_id = %s OR user_id IS NULL
                ORDER BY created_at DESC;
                """,
                (user_id,)
            )
            return cursor.fetchall()
    except Exception as e:
        print(f"Error fetching categories: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: uuid.UUID,
    category: CategoryUpdate,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            # Users can only update their own categories, not global ones
            cursor.execute(
                """
                UPDATE categories
                SET name = %s,
                    description = %s
                WHERE id = %s AND user_id = %s
                RETURNING id, name, description, created_at;
                """,
                (category.name, category.description, str(category_id), user_id)
            )
            updated_category = cursor.fetchone()
            if not updated_category:
                raise HTTPException(status_code=404, detail="Category not found or unauthorized")
                
        db.commit()
        return updated_category
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print(f"Error updating category: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/{category_id}")
def delete_category(
    category_id: uuid.UUID,
    db=Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    try:
        with db.cursor() as cursor:
            # Users can only delete their own categories
            cursor.execute(
                """
                DELETE FROM categories
                WHERE id = %s AND user_id = %s
                RETURNING id;
                """,
                (str(category_id), user_id)
            )
            deleted_category = cursor.fetchone()
            if not deleted_category:
                raise HTTPException(status_code=404, detail="Category not found or unauthorized")
                
        db.commit()
        return {"message": "Category deleted successfully"}
    except psycopg2.IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Cannot delete category because it is in use")
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print(f"Error deleting category: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

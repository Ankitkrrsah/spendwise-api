from fastapi import FastAPI
from api.auth import router as auth_router
from api.expenses import router as expenses_router
from api.home import router as home_router
from api.categories import router as categories_router

app = FastAPI(title="FinTrack API", description="MVP SpendWise API")

app.include_router(home_router)
app.include_router(auth_router)
app.include_router(categories_router)
app.include_router(expenses_router)

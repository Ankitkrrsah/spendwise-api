from fastapi import FastAPI
from api.auth import router as auth_router
from api.home import router as home_router

app = FastAPI(title="FinTrack API", description="MVP Authentication API")

app.include_router(home_router)
app.include_router(auth_router)


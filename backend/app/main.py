from fastapi import FastAPI

from app.auth.router import router as auth_router
from app.bookings.router import router as bookings_router
from app.events.router import router as events_router


app = FastAPI()
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)

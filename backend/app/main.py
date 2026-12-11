from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

HEALTH_STATUS = {"status": "ok"}

app = FastAPI(title="Event Ticket Booking System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return HEALTH_STATUS

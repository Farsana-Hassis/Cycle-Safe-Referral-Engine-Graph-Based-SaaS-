from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import referral, dashboard, fraud, user

app = FastAPI(title="Referral Engine", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(referral.router)
app.include_router(dashboard.router)
app.include_router(fraud.router)
app.include_router(user.router)

@app.get("/")
def read_root():
    return {"status": "ok"}

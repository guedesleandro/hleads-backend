from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, webhooks, leads, clients, users

app = FastAPI(title="h.leads API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",    # Frontend local
        "http://127.0.0.1:3000",   # Frontend com IP
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(webhooks.router)
app.include_router(leads.router)
app.include_router(clients.router, prefix="/api", tags=["clients"])
app.include_router(users.router, prefix="/api", tags=["users"])


@app.get("/")
async def root():
    return {"message": "h.leads API v1.0.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}


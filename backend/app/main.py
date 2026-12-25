from fastapi import FastAPI

from .routers import symptoms

app = FastAPI(title="DocPup API")
app.include_router(symptoms.router)
from fastapi import FastAPI

from .routers import assessments, symptoms

app = FastAPI(title="DocPup API")
app.include_router(symptoms.router)
app.include_router(assessments.router)
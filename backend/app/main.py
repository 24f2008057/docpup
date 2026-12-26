from fastapi import FastAPI

from .database import engine
from .models import Base
from .routers import assessments, symptoms

# Temporary until database migrations are added
Base.metadata.create_all(engine)

app = FastAPI(title="DocPup API")
app.include_router(symptoms.router)
app.include_router(assessments.router)
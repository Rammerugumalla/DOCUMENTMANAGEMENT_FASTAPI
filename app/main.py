from fastapi import FastAPI
from fastapi.security import HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.openapi.utils import get_openapi

from app.database import engine, Base
from app.routes import auth, document_routes
from app.models import user, document
from app.core.seed import seed_admin
from app.core.exceptions import http_exception_handler, global_exception_handler

# -----------------------------
# Create DB tables
# -----------------------------
# Only for initial development; in production rely on Alembic migrations
Base.metadata.create_all(bind=engine)

# -----------------------------
# Initialize FastAPI app
# -----------------------------
app = FastAPI(
    title="Document Management API",
    version="1.0.0",
    description=(
        "API for managing documents. Users can upload documents, "
        "Admins can approve/reject, and RBAC is enforced."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

# -----------------------------
# JWT Bearer Security for Swagger
# -----------------------------
bearer_scheme = HTTPBearer(auto_error=False)

# -----------------------------
# Register Exception Handlers
# -----------------------------
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)

# -----------------------------
# Include Routers
# -----------------------------

app.include_router(document_routes.router)  # Prefix handled inside router

# -----------------------------
# Home Route
# -----------------------------
@app.get("/", tags=["Home"])
def home() -> dict:
    """
    Root endpoint to check if the API is running
    """
    return {"message": "API Running Successfully 🚀"}

# -----------------------------
# Seed Admin on Startup
# -----------------------------
@app.on_event("startup")
def startup_event() -> None:
    """
    Run initial tasks on server startup, such as seeding the admin
    """
    seed_admin()

# -----------------------------
# Custom OpenAPI / Swagger with JWT
# -----------------------------
def custom_openapi():
    """
    Customize OpenAPI schema to include JWT Bearer globally
    """
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="Document Management API",
        version="1.0.0",
        description="API for uploading, approving, and managing documents with role-based access control",
        routes=app.routes,
    )

    # Add Bearer Auth globally
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }

    # Apply security to all endpoints
    for path in openapi_schema["paths"].values():
        for method in path.values():
            method["security"] = [{"BearerAuth": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

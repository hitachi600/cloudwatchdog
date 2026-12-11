"""AWS Lambda handler for Amazon API Gateway HTTP API (v2)."""

from app.main import app
from mangum import Mangum

handler = Mangum(app, lifespan="off")

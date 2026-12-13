from fastapi import Request
from server.logs.logger import logger, logging_context

def register_middleware(app):
    @app.middleware("http")
    async def logging_middleware(request: Request, call_next):
        with logging_context("API"):
            logger.info("Request started: %s", request.url.path)

            response = await call_next(request)

            logger.info("Request finished: %s\n", request.url.path)
            return response
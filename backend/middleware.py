import time
import uuid
import logging
from collections import defaultdict
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("middleware")


class RequestIdMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds a unique Request ID to every request.
    Useful for distributed tracing and log correlation.
    """
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Log start of request
        logger.info(f"Request started: {request.method} {request.url} [ID: {request_id}]")
        
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Add Header
        response.headers["X-Request-ID"] = request_id
        
        # Log completion
        logger.info(f"Request completed: {response.status_code} (took {process_time:.3f}s) [ID: {request_id}]")
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int = 100):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # 1 minute
        self.request_counts = defaultdict(list)
    
    def _clean_old_requests(self, ip: str, current_time: float):
        """Remove requests older than the window size."""
        cutoff = current_time - self.window_size
        self.request_counts[ip] = [
            ts for ts in self.request_counts[ip] 
            if ts > cutoff
        ]
    
    async def dispatch(self, request: Request, call_next):
        """Process the request and apply rate limiting."""
        
        client_ip = request.client.host
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        
        # Skip rate limiting for health/docs
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        current_time = time.time()
        self._clean_old_requests(client_ip, current_time)
        
        if len(self.request_counts[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "retry_after": 60}
            )
        
        self.request_counts[client_ip].append(current_time)
        return await call_next(request)

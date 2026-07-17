import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .deps import DB_PATH
from .logging_utils import C, log_request, log_response, log_result
from .routers import sessions, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(
        f"\n{C.CYAN}Focus API{C.RESET}\n"
        f"  storage : {C.YELLOW}{DB_PATH}{C.RESET}\n"
        f"  docs    : {C.DIM}http://127.0.0.1:8000/docs{C.RESET}\n",
        flush=True,
    )
    yield


app = FastAPI(
    title="Focus API",
    version="0.1.0",
    summary="Tasks and Pomodoro sessions for the Focus app.",
    lifespan=lifespan,
)

# The Vite dev server proxies /api, so the browser makes same-origin requests and
# never needs CORS. These origins cover calling the API directly instead.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_traffic(request: Request, call_next):
    """Print every request and its response, so traffic is visible live."""
    path = request.url.path
    if request.url.query:
        path = f"{path}?{request.url.query}"

    log_request(request.method, path)
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    log_response(request.method, path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(RequestValidationError)
async def log_validation_errors(request: Request, exc: RequestValidationError):
    """Show *why* a 422 happened instead of just the status code.

    Returns the same body shape FastAPI's default handler does, so the client
    contract is unchanged.
    """
    for error in exc.errors():
        field = ".".join(str(part) for part in error["loc"][1:]) or "body"
        log_result(f"{C.RED}rejected{C.RESET}{C.DIM} {field}: {error['msg']}")
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


app.include_router(tasks.router)
app.include_router(sessions.router)


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "storage": str(DB_PATH)}

import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .logging_utils import C, log_request, log_response, log_result
from .routers import sessions, tasks

app = FastAPI(
    title="Focus API",
    version="0.1.0",
    summary="Tasks and Pomodoro sessions for the Focus app.",
)

# The Vite dev server proxies /api, so same-origin requests work without CORS.
# These origins cover hitting the API directly from a browser or another port.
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

    Reproduces FastAPI's default 422 body so the client contract is unchanged.
    """
    for error in exc.errors():
        field = ".".join(str(p) for p in error["loc"][1:]) or "body"
        log_result(f"{C.RED}rejected{C.RESET}{C.DIM} {field}: {error['msg']}")
    return JSONResponse(status_code=422, content={"detail": jsonable_errors(exc)})


def jsonable_errors(exc: RequestValidationError) -> list[dict]:
    from fastapi.encoders import jsonable_encoder

    return jsonable_encoder(exc.errors())


app.include_router(tasks.router)
app.include_router(sessions.router)


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "storage": "in-memory (mock)"}


@app.on_event("startup")
async def announce() -> None:
    print(
        f"\n{C.CYAN}Focus API{C.RESET} — storage: {C.YELLOW}in-memory mock "
        f"(data resets on restart){C.RESET}\n"
        f"{C.DIM}Interactive docs: http://127.0.0.1:8000/docs{C.RESET}\n",
        flush=True,
    )

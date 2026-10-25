import os
import uvicorn
from app.config import settings

if __name__ == "__main__":
    host = os.getenv("BACKEND_HOST") or settings.BACKEND_HOST or os.getenv("SERVER_HOST") or settings.SERVER_HOST or "0.0.0.0"
    port = int(os.getenv("BACKEND_PORT") or settings.BACKEND_PORT or 8000)
    uvicorn.run("app.main:app", host=host, port=port, reload=True)


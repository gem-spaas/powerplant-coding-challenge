import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()


@app.get("/")
def root() -> JSONResponse:
    return JSONResponse(content={"message": "Boas xente!!!"})


@app.get("/health", tags=["health"])
def health() -> JSONResponse:
    return JSONResponse(content={"status": "ok"})


def main():
    import os

    PORT = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()

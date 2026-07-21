from fastapi import FastAPI


app = FastAPI(
    title="三文鱼智能投喂管理系统",
    version="0.1.0",
)


@app.get("/health", tags=["系统"])
async def health() -> dict[str, str]:
    return {"status": "ok"}

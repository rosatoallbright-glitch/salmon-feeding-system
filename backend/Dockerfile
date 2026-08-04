FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
# 构建时走清华 PyPI 镜像（避免容器内 pip 走 docker hub 网络不稳）
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && python -m src.seed && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload"]

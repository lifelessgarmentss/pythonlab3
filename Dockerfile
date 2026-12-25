FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY ipfs_node ./ipfs_node
COPY uploader ./uploader
CMD ["python", "-m", "uvicorn", "ipfs_node.main:app", "--host", "0.0.0.0", "--port", "8000"]

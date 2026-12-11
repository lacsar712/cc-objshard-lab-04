FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY . /app/backend
ENV PYTHONPATH=/app/backend
ENV PYTHONUNBUFFERED=1
ENV LAB_FRONTEND=/app/frontend
ENV OBJSHARD_DATA=/data
ENV OBJSHARD_PORT=15300
EXPOSE 15300
CMD ["python", "-m", "main"]

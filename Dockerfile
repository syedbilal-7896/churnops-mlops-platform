FROM python:3.12-slim
WORKDIR /app
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -c requirements-dev.txt fastapi uvicorn prometheus-client streamlit numpy pandas plotly
COPY src src
COPY dashboard dashboard
COPY reports reports
COPY artifacts artifacts
ENV PYTHONPATH=/app/src HOME=/tmp OPENBLAS_NUM_THREADS=1
USER 10001
CMD ["uvicorn","churnops.api:app","--host","0.0.0.0","--port","8000"]

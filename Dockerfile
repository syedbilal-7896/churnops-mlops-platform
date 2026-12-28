FROM python:3.12-alpine AS api
RUN apk upgrade --no-cache
WORKDIR /app
COPY locks/api.txt /tmp/runtime.txt
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1 && python -m pip install --only-binary=:all: --no-cache-dir -r /tmp/runtime.txt && pip check && python -m pip uninstall -y pip
RUN python -c "import importlib.util as u; assert u.find_spec('pip') is None"
COPY src/churnops/__init__.py src/churnops/api.py /app/churnops/
COPY artifacts/model.json /app/artifacts/model.json
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 CHURNOPS_SHA256=4099156b50740e196240d1048b21fc341d9165d0c69b069485bf1a72b3a69a10
USER 10001
CMD ["uvicorn","churnops.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]

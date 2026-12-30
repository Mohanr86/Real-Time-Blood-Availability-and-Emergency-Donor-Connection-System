FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN --mount=type=secret,id=trust if [ -f /run/secrets/trust ]; then export PIP_CERT=/run/secrets/trust; fi; pip install --no-cache-dir -r requirements.txt
COPY backend backend
RUN chmod -R a+rX backend && useradd -m lifelink && mkdir models && chown lifelink models
USER lifelink
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0"]

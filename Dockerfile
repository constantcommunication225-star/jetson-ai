FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd -m jetson && mkdir -p /data && chown jetson /data
USER jetson
# La clé API et le code admin se donnent en variables d'environnement (jamais dans l'image) :
#   ANTHROPIC_API_KEY, ADMIN_CODE (12 caractères minimum). Derrière un proxy HTTPS : TRUST_PROXY=1.
ENV HOST=0.0.0.0 DATA_DIR=/data PORT=8000
EXPOSE 8000
VOLUME /data
CMD ["python", "jetson_server.py"]

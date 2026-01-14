FROM python:3.11-slim

WORKDIR /app

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY src/ ./src/

# Copiar estructura completa de reglas
# Primero copiamos todo el directorio rules
COPY rules /app/rules

# Exponer puerto (si fastMCP usa uno específico)
EXPOSE 8000

# Variables de entorno por defecto
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

# Ejecutar el servidor
CMD ["python", "-m", "mcp_rules_server.main"]

# Use Python 3.12 slim image as the base
FROM python:3.12-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    POETRY_HOME=/opt/poetry \
    PATH="/opt/poetry/bin:$PATH"

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        nano \
        build-essential \
        libmagic-dev   \
        mime-support \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && chmod a+x /opt/poetry/bin/poetry

# Set the working directory
WORKDIR /app

# Copy all project files
COPY . .

# Create necessary directories
RUN mkdir -p /app/media /app/staticfiles /app/data

# Configure poetry to not create virtual environment
RUN poetry config virtualenvs.create false

# Install dependencies as root
RUN poetry install

# Install Gunicorn
RUN poetry add gunicorn

# Create a non-root user
RUN useradd -m appuser

# Change ownership of the app directory to the non-root user
RUN chown -R appuser:appuser /app

# Switch to the non-root user
USER appuser

# Expose port
EXPOSE 8000

# Run gunicorn using poetry
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "core.wsgi:application"]

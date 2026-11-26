FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy package files
COPY pyproject.toml README.md /app/
COPY second_opinion/ /app/second_opinion/
COPY fixtures/ /app/fixtures/

# Install second-opinion
RUN pip install --no-cache-dir .

ENTRYPOINT ["so"]
CMD ["analyze", "--help"]

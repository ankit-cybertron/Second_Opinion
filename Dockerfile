FROM python:3.12-alpine

WORKDIR /app

# Copy package files
COPY pyproject.toml README.md /app/
COPY second_opinion/ /app/second_opinion/
COPY fixtures/ /app/fixtures/

# Install second-opinion
RUN pip install --no-cache-dir .

ENTRYPOINT ["so"]
CMD ["analyze", "--help"]

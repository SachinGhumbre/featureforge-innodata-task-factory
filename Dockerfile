FROM python:3.12-slim

WORKDIR /workspace
RUN apt-get update && apt-get install -y --no-install-recommends git docker.io && rm -rf /var/lib/apt/lists/*
COPY requirements.txt pyproject.toml README.md /workspace/
COPY src /workspace/src
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -e .

ENTRYPOINT ["featureforge"]
CMD ["--help"]

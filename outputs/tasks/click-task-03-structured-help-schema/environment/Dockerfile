FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN git clone --filter=blob:none https://github.com/pallets/click.git /app \
    && git checkout 934813e4d421071a1b3db3973c02fe2721359a6e
RUN pip install --no-cache-dir -e . "pytest<9"
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["bash"]

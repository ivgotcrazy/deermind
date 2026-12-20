FROM docker.io/library/postgres:17.12@sha256:0d938e975177bef9f1f61f3f9dbcf2e0aa0a139568f66d3415ed8892eb97f6ac
RUN apt-get update -qq \
    && apt-get install -y --no-install-recommends --no-upgrade postgresql-17-pgvector=1.0.0-1.pgdg13+1 \
    && test -f "$(pg_config --sharedir)/extension/vector.control" \
    && rm -rf /var/lib/apt/lists/*

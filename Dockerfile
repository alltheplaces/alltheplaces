FROM python:3.11-bookworm

# install uv to manage python
COPY --from=ghcr.io/astral-sh/uv:0.7.19 /uv /uvx /bin/

# install some dependencies that are useful for the build
RUN apt-get update \
 && apt-get install -qq -y \
    jq \
    git \
    curl \
    zip \
 && rm -rf /var/lib/apt/lists/*

# install tippecanoe
ARG TIPPECANOE_VERSION=2.78.0
RUN curl -sL https://github.com/felt/tippecanoe/archive/refs/tags/${TIPPECANOE_VERSION}.tar.gz | tar -xz \
 && cd tippecanoe-${TIPPECANOE_VERSION} \
 && make -j \
 && make install \
 && cd .. \
 && rm -rf tippecanoe-${TIPPECANOE_VERSION}

# install dependencies from uv
COPY pyproject.toml pyproject.toml
COPY uv.lock uv.lock
RUN uv sync --frozen

# libpostal data for ci/libpostal_addresses.py
ENV LIBPOSTAL_DATA_DIR=/opt/libpostal_data
COPY ci/download_libpostal_data.sh ci/download_libpostal_data.sh
RUN ./ci/download_libpostal_data.sh

RUN uv run playwright install-deps \
 && uv run playwright install firefox

RUN uv run camoufox fetch

COPY . .

ARG GIT_COMMIT
ENV GIT_COMMIT=$GIT_COMMIT

CMD ["./ci/run_all_spiders.sh"]

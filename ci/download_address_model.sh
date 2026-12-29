#!/bin/bash
# Download the address parser model (~18 MB) that ci/parse_street_addresses.py needs.
# Skipped if ADDRESSPARSER_DATA_DIR already holds it, so a cached directory is reused.
set -e

: "${ADDRESSPARSER_DATA_DIR:?ADDRESSPARSER_DATA_DIR must be set}"

if [ -f "${ADDRESSPARSER_DATA_DIR}/model.bin" ]; then
    echo "address parser model already present in ${ADDRESSPARSER_DATA_DIR}"
    exit 0
fi

mkdir -p "${ADDRESSPARSER_DATA_DIR}"
curl -sSfL -o "${ADDRESSPARSER_DATA_DIR}/model.bin" https://github.com/openaddresses/extracter/releases/download/v0.1.0/model.bin

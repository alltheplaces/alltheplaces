#!/bin/bash
# Download the libpostal base and parser data (~1.8 GB) that ci/libpostal_addresses.py needs.
# Skipped if LIBPOSTAL_DATA_DIR already holds the data, so a cached directory is reused.
set -e

: "${LIBPOSTAL_DATA_DIR:?LIBPOSTAL_DATA_DIR must be set}"

if [ -d "${LIBPOSTAL_DATA_DIR}/address_parser" ] && [ -d "${LIBPOSTAL_DATA_DIR}/transliteration" ]; then
    echo "libpostal data already present in ${LIBPOSTAL_DATA_DIR}"
    exit 0
fi

mkdir -p "${LIBPOSTAL_DATA_DIR}"
uv run python -c "
import os
from libpypostal import data_utils
for part in ('base', 'parser'):
    data_utils.download_libpostal_data(os.environ['LIBPOSTAL_DATA_DIR'], file=part)
"

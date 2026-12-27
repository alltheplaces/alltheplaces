#!/usr/bin/env bash
echo "git revision: ${GIT_COMMIT}"

if [ -z "${S3_BUCKET}" ]; then
    (>&2 echo "Please set S3_BUCKET environment variable")
    exit 1
fi

if [ -z "${GITHUB_WORKSPACE}" ]; then
    (>&2 echo "Please set GITHUB_WORKSPACE environment variable")
    exit 1
fi

if [ -z "${GITHUB_TOKEN}" ]; then
    (>&2 echo "Please set GITHUB_TOKEN environment variable")
    exit 1
fi

GITHUB_AUTH="scraperbot:${GITHUB_TOKEN}"

RUN_START=$(date -u +%Y-%m-%dT%H:%M:%SZ)
RUN_TIMESTAMP=$(date -u +%F-%H-%M-%S)
RUN_KEY_PREFIX="runs/${RUN_TIMESTAMP}"
RUN_S3_PREFIX="s3://${S3_BUCKET}/${RUN_KEY_PREFIX}"
RUN_R2_PREFIX="s3://${R2_BUCKET}/${RUN_KEY_PREFIX}"
RUN_URL_PREFIX="https://alltheplaces-data.openaddresses.io/${RUN_KEY_PREFIX}"
SPIDER_RUN_DIR="${GITHUB_WORKSPACE}/output"
PARALLELISM=${PARALLELISM:-12}
SPIDER_TIMEOUT=${SPIDER_TIMEOUT:-28800} # default to 8 hours

mkdir -p "${SPIDER_RUN_DIR}"

(>&2 echo "Writing to ${SPIDER_RUN_DIR}")
# Slowest spiders first, each with the one module it lives in. Pointing SPIDER_MODULES at that module
# keeps scrapy from importing all ~6000 spiders (~500 MB and ~2 CPU-seconds) in every spider process.
uv run python ci/list_spiders.py > "${SPIDER_RUN_DIR}/spider_list.txt" || exit 1
while read -r spider module
do
    # The CLOSESPIDER_TIMEOUT setting is used to limit the maximum run time of each spider.
    # Sometimes spiders can hang during network operations, so we use the timeout command to enforce
    # a hard limit slightly longer than CLOSESPIDER_TIMEOUT to ensure the spider is killed.
    echo "timeout -k 15m 495m uv run scrapy crawl --output ${SPIDER_RUN_DIR}/output/${spider}.geojson:geojson --output ${SPIDER_RUN_DIR}/output/${spider}.ndgeojson:ndgeojson --logfile ${SPIDER_RUN_DIR}/logs/${spider}.txt --loglevel ERROR --set TELNETCONSOLE_ENABLED=0 --set SPIDER_MODULES=${module} --set CLOSESPIDER_TIMEOUT=${SPIDER_TIMEOUT} --set LOGSTATS_FILE=${SPIDER_RUN_DIR}/stats/${spider}.json ${spider}; echo ${spider} \$? >> ${SPIDER_RUN_DIR}/exit_codes.txt" >> ${SPIDER_RUN_DIR}/commands.txt
done < "${SPIDER_RUN_DIR}/spider_list.txt"

mkdir -p "${SPIDER_RUN_DIR}/logs"
mkdir -p "${SPIDER_RUN_DIR}/stats"
mkdir -p "${SPIDER_RUN_DIR}/output"
SPIDER_COUNT=$(wc -l < "${SPIDER_RUN_DIR}/commands.txt" | tr -d ' ')

# Send a message to Slack that we're starting
if [ -z "${SLACK_WEBHOOK_URL}" ]; then
    (>&2 echo "Skipping Slack notification because SLACK_WEBHOOK_URL environment variable not set")
else
    curl -X POST \
         --silent \
         -H 'Content-type: application/json' \
         --data "{\"text\": \"Starting run ${RUN_TIMESTAMP} with ${SPIDER_COUNT} spiders\"}" \
         "${SLACK_WEBHOOK_URL}"

    # Set a hook to send a message to Slack when the job completes, including the exit code
    trap '{
        retval=$?
        if [ $retval -eq 0 ]; then
            curl -X POST \
                 --silent \
                 -H "Content-type: application/json" \
                 --data "{\"text\": \"Run ${RUN_TIMESTAMP} completed successfully with ${SPIDER_COUNT} spiders\"}" \
                 "${SLACK_WEBHOOK_URL}"
        else
            curl -X POST \
                 --silent \
                 -H "Content-type: application/json" \
                 --data "{\"text\": \"Run ${RUN_TIMESTAMP} failed with exit code ${retval} with ${SPIDER_COUNT} spiders\"}" \
                 "${SLACK_WEBHOOK_URL}"
        fi
    }' EXIT
fi

(>&2 echo "Host: $(nproc) CPUs,$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2), memory.max $(cat /sys/fs/cgroup/memory.max 2>/dev/null)")
(>&2 echo "Running ${SPIDER_COUNT} spiders ${PARALLELISM} at a time")
# Once a minute, log resource pressure and any spider running past its 8h limit, to find what slows down
# or hangs a run. Overdue spiders are still alive after CLOSESPIDER_TIMEOUT, so they are likely stuck.
monitor() {
    while sleep 60; do
        (>&2 echo "monitor: load $(cut -d' ' -f1-3 /proc/loadavg)" \
            "cpu_psi [$(grep -m1 some /proc/pressure/cpu 2>/dev/null)] mem_psi [$(grep -m1 some /proc/pressure/memory 2>/dev/null)]" \
            "mem_available_mb $(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)" \
            "task_mem_mb $(curl -s --max-time 5 "${ECS_CONTAINER_METADATA_URI_V4}/task/stats" | jq -r '[.[] | .memory_stats.usage] | add / 1048576 | floor')" \
            "top_rss_mb [$(ps -eo rss=,args= --sort=-rss | awk '/bin\/scrapy crawl/ && n++ < 3 {printf "%s:%d ", $NF, $1 / 1024}')]" \
            "tcp_established $(cat /proc/net/tcp /proc/net/tcp6 | awk '$4 == "01"' | wc -l)" \
            "scrapy_procs $(pgrep -fc 'bin/scrapy crawl')" \
            "overdue [$(ps -eo etimes=,args= | awk '/bin\/scrapy crawl/ && $1 > 29000 {print $NF}' | tr '\n' ' ')]")
    done
}
monitor &
MONITOR_PID=$!

SECONDS=0
xargs -P "${PARALLELISM}" -a "${SPIDER_RUN_DIR}/commands.txt" -I CMD sh -c "CMD || true"
retval=$?
kill "${MONITOR_PID}"
(>&2 echo "Spiders took ${SECONDS}s wall time; CPU time (user sys) of this shell then its children: $(times | tr '\n' ' ')")
# 137 is a SIGKILL (usually the OOM killer), 124 and 143 are timeout's limit and SIGTERM.
(>&2 echo "Spider exit codes (count code): $(awk '$2 != 0 {print $2}' "${SPIDER_RUN_DIR}/exit_codes.txt" | sort | uniq -c | tr '\n' ' ')")
(>&2 echo "Spiders killed or timed out: $(awk '$2 >= 124 {print $1 ":" $2}' "${SPIDER_RUN_DIR}/exit_codes.txt" | tr '\n' ' ')")
(>&2 echo "cgroup memory events: $(tr '\n' ' ' < /sys/fs/cgroup/memory.events 2>/dev/null)")

if [ ! $retval -eq 0 ]; then
    (>&2 echo "xargs failed with exit code ${retval}")
    exit 1
fi
(>&2 echo "Done running spiders")

# A spider process killed mid-crawl (OOM, timeout, crash) never gets to write
# its GeoJSON trailer, leaving output/*.geojson invalid and output/*.ndgeojson
# with a malformed trailing line - the latter breaks the parquet build for
# every spider, not just the one that was killed, since it's read in one
# batch below. Repair before anything downstream consumes these files.
(>&2 echo "Repairing any GeoJSON output left incomplete by a killed spider")
uv run python ci/repair_truncated_geojson.py --directory "${SPIDER_RUN_DIR}/output"

# Fill in housenumber and street for features that only have a combined street address.
# This must happen before the pmtiles and parquet are built from the output.
(>&2 echo "Parsing street addresses with addressparser")
uv run python -m ci.parse_street_addresses --directory "${SPIDER_RUN_DIR}/output" --stats-directory "${SPIDER_RUN_DIR}/stats"

OUTPUT_LINECOUNT=$(cat "${SPIDER_RUN_DIR}"/output/*.geojson | wc -l | tr -d ' ')
(>&2 echo "Generated ${OUTPUT_LINECOUNT} lines")

tippecanoe --cluster-distance=25 \
           --drop-rate=1 \
           --maximum-zoom=15 \
           --cluster-maxzoom=g \
           --maximum-tile-bytes=10000000 \
           --layer="alltheplaces" \
           --read-parallel \
           --attribution="<a href=\"https://www.alltheplaces.xyz/\">All the Places</a> ${RUN_TIMESTAMP}" \
           -o "${SPIDER_RUN_DIR}/output.pmtiles" \
           "${SPIDER_RUN_DIR}"/output/*.geojson \
           2>&1 | grep -v -E '^\s*[0-9]+\.[0-9]+%\s|^Reordering geometry:\s*[0-9]|^Read [0-9]+\.[0-9]+ million features|^Sorting\.\.\.' >&2
retval=${PIPESTATUS[0]}
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't generate pmtiles, won't include in output")
    include_pmtiles=false
else
    (>&2 echo "Done generating pmtiles")
    include_pmtiles=true
fi

uv run python ci/ndgeojsons_to_parquet.py \
    --directory "${SPIDER_RUN_DIR}/output" \
    --output "${SPIDER_RUN_DIR}/output.parquet"
retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't create parquet file from ndgeojsons, won't include in output")
    include_parquet=false
else
    include_parquet=true
fi

# Clean up ndgeojson files as they are packed into parquet and no longer needed
rm "${SPIDER_RUN_DIR}"/output/*.ndgeojson

(>&2 echo "Done creating parquet file")

uv run scrapy insights --atp-nsi-osm "${SPIDER_RUN_DIR}/output" --outfile "${SPIDER_RUN_DIR}/stats/_insights.json"
(>&2 echo "Done comparing against Name Suggestion Index and OpenStreetMap")

(>&2 echo "Writing out summary JSON")
echo "{\"count\": ${SPIDER_COUNT}, \"results\": []}" >> "${SPIDER_RUN_DIR}/stats/_results.json"
for spider in $(uv run scrapy list)
do
    statistics_json="${SPIDER_RUN_DIR}/stats/${spider}.json"

    if [ ! -f "${statistics_json}" ]; then
        (>&2 echo "Couldn't find ${statistics_json}")
        continue
    fi

    feature_count=$(jq --raw-output '.item_scraped_count' "${statistics_json}")
    retval=$?
    if [ ! $retval -eq 0 ] || [ -z "${feature_count}" ] || [ "${feature_count}" == "null" ]; then
        feature_count="0"
    fi

    error_count=$(jq --raw-output '."log_count/ERROR"' "${statistics_json}")
    retval=$?
    if [ ! $retval -eq 0 ] || [ -z "${error_count}" ] || [ "${error_count}" == "null" ]; then
        error_count="0"
    fi

    elapsed_time=$(jq --raw-output '.elapsed_time_seconds' "${statistics_json}")
    retval=$?
    if [ ! $retval -eq 0 ] || [ -z "${elapsed_time}" ] || [ "${elapsed_time}" == "null" ]; then
        elapsed_time="0"
    fi

    spider_filename=$(uv run scrapy spider_filename "${spider}")

    # use JQ to create an overall results JSON
    if jq --compact-output \
        --arg spider_name "${spider}" \
        --arg spider_feature_count "${feature_count}" \
        --arg spider_error_count "${error_count}" \
        --arg spider_elapsed_time "${elapsed_time}" \
        --arg spider_filename "${spider_filename}" \
        '.results += [{"spider": $spider_name, "filename": $spider_filename, "errors": $spider_error_count | tonumber, "features": $spider_feature_count | tonumber, "elapsed_time": $spider_elapsed_time | tonumber}]' \
        "${SPIDER_RUN_DIR}/stats/_results.json" > "${SPIDER_RUN_DIR}/stats/_results.json.tmp"
    then
        mv "${SPIDER_RUN_DIR}/stats/_results.json.tmp" "${SPIDER_RUN_DIR}/stats/_results.json"
    else
        (>&2 echo "Couldn't add ${spider} to the summary JSON")
    fi
done
(>&2 echo "Wrote out summary JSON")

(>&2 echo "Compressing output files")
(cd "${SPIDER_RUN_DIR}" && zip -qr output.zip output)

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't zip output dir")
    exit 1
fi

(>&2 echo "Compressing log files")
(cd "${SPIDER_RUN_DIR}" && zip -qr logs.zip logs)

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't zip logs dir")
    exit 1
fi

(>&2 echo "Saving log and output files to ${RUN_S3_PREFIX}")
uv run aws s3 sync \
    --only-show-errors \
    "${SPIDER_RUN_DIR}/" \
    "${RUN_S3_PREFIX}/"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't sync to s3")
    exit 1
fi

(>&2 echo "Saving log and output files to ${RUN_R2_PREFIX}")
AWS_ACCESS_KEY_ID="${R2_ACCESS_KEY_ID}" \
AWS_SECRET_ACCESS_KEY="${R2_SECRET_ACCESS_KEY}" \
uv run aws s3 sync \
    --endpoint-url="${R2_ENDPOINT_URL}" \
    --only-show-errors \
    "${SPIDER_RUN_DIR}/" \
    "${RUN_R2_PREFIX}/"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't sync to r2")
    exit 1
fi

(>&2 echo "Saving embed to https://data.alltheplaces.xyz/runs/latest/info_embed.html")
OUTPUT_FILESIZE=$(du -b "${SPIDER_RUN_DIR}/output.zip"  | awk '{ print $1 }')
OUTPUT_FILESIZE_PRETTY=$(echo "$OUTPUT_FILESIZE" | numfmt --to=si --format=%0.1f)
cat > "${SPIDER_RUN_DIR}/info_embed.html" << EOF
<html><body>
<a href="${RUN_URL_PREFIX}/output.zip">Download</a>
(${OUTPUT_FILESIZE_PRETTY})<br/><small>$(printf "%'d" "${OUTPUT_LINECOUNT}") rows from
${SPIDER_COUNT} spiders, updated $(date)</small>
</body></html>
EOF

uv run aws s3 cp \
    --only-show-errors \
    --content-type "text/html; charset=utf-8" \
    "${SPIDER_RUN_DIR}/info_embed.html" \
    "s3://${S3_BUCKET}/runs/latest/info_embed.html"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't save info embed to s3")
    exit 1
fi

RUN_END=$(date -u +%Y-%m-%dT%H:%M:%SZ)

(>&2 echo "Creating latest.json")

jq -n --compact-output \
    --arg run_id "${RUN_TIMESTAMP}" \
    --arg run_output_url "${RUN_URL_PREFIX}/output.zip" \
    --arg run_pmtiles_url "${RUN_URL_PREFIX}/output.pmtiles" \
    --arg run_parquet_url "${RUN_URL_PREFIX}/output.parquet" \
    --arg run_stats_url "${RUN_URL_PREFIX}/stats/_results.json" \
    --arg run_insights_url "${RUN_URL_PREFIX}/stats/_insights.json" \
    --arg run_start_time "${RUN_START}" \
    --arg run_end_time "${RUN_END}" \
    --arg run_output_size "${OUTPUT_FILESIZE}" \
    --arg run_spider_count "${SPIDER_COUNT}" \
    --arg run_line_count "${OUTPUT_LINECOUNT}" \
    '{"run_id": $run_id, "output_url": $run_output_url, "pmtiles_url": $run_pmtiles_url, "parquet_url": $run_parquet_url, "stats_url": $run_stats_url, "insights_url": $run_insights_url, "start_time": $run_start_time, "end_time": $run_end_time, "size_bytes": $run_output_size | tonumber, "spiders": $run_spider_count | tonumber, "total_lines": $run_line_count | tonumber }' \
    > latest.json

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't create latest.json")
    exit 1
fi

uv run aws s3 cp \
    --only-show-errors \
    latest.json \
    "s3://${S3_BUCKET}/runs/latest.json"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't copy latest.json to S3")
    exit 1
fi

AWS_ACCESS_KEY_ID="${R2_ACCESS_KEY_ID}" \
AWS_SECRET_ACCESS_KEY="${R2_SECRET_ACCESS_KEY}" \
uv run aws s3 \
    --endpoint-url="${R2_ENDPOINT_URL}" \
    cp \
    --only-show-errors \
    latest.json \
    "s3://${R2_BUCKET}/runs/latest.json"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't copy latest.json to R2")
    exit 1
fi

(>&2 echo "Saved latest.json to https://data.alltheplaces.xyz/runs/latest.json")

(>&2 echo "Creating history.json")

uv run aws s3 cp \
    --only-show-errors \
    "s3://${S3_BUCKET}/runs/history.json" \
    history.json

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't copy history.json from S3")
    exit 1
fi

if [ ! -s history.json ]; then
    echo '[]' > history.json
fi

jq --compact-output \
    --argjson latest_run_info "$(<latest.json)" \
    '. += [$latest_run_info]' history.json > history.json.tmp

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't append latest.json to history.json")
    exit 1
fi

mv history.json.tmp history.json

(>&2 echo "Saving history.json to https://data.alltheplaces.xyz/runs/history.json")

uv run aws s3 cp \
    --only-show-errors \
    history.json \
    "s3://${S3_BUCKET}/runs/history.json"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't copy history.json to S3")
    exit 1
fi

AWS_ACCESS_KEY_ID="${R2_ACCESS_KEY_ID}" \
AWS_SECRET_ACCESS_KEY="${R2_SECRET_ACCESS_KEY}" \
uv run aws s3 \
    --endpoint-url="${R2_ENDPOINT_URL}" \
    cp \
    --only-show-errors \
    history.json \
    "s3://${R2_BUCKET}/runs/history.json"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't copy history.json to R2")
    exit 1
fi

# Update the latest/ directory with redirects to the latest run
touch "${SPIDER_RUN_DIR}/latest_placeholder.txt"

uv run aws s3 cp \
    --only-show-errors \
    --website-redirect="${RUN_URL_PREFIX}/output.zip" \
    "${SPIDER_RUN_DIR}/latest_placeholder.txt" \
    "s3://${S3_BUCKET}/runs/latest/output.zip"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Couldn't update latest/output.zip redirect")
fi

if [ "${include_pmtiles}" = true ]; then
    uv run aws s3 cp \
        --only-show-errors \
        --website-redirect="${RUN_URL_PREFIX}/output.pmtiles" \
        "${SPIDER_RUN_DIR}/latest_placeholder.txt" \
        "s3://${S3_BUCKET}/runs/latest/output.pmtiles"

    retval=$?
    if [ ! $retval -eq 0 ]; then
        (>&2 echo "Couldn't update latest/output.pmtiles redirect")
    fi
else
    (>&2 echo "Skipping latest/output.pmtiles redirect because pmtiles generation failed")
fi

if [ "${include_parquet}" = true ]; then
    uv run aws s3 cp \
        --only-show-errors \
        --website-redirect="${RUN_URL_PREFIX}/output.parquet" \
        "${SPIDER_RUN_DIR}/latest_placeholder.txt" \
        "s3://${S3_BUCKET}/runs/latest/output.parquet"

    retval=$?
    if [ ! $retval -eq 0 ]; then
        (>&2 echo "Couldn't update latest/output.parquet redirect")
    fi
else
    (>&2 echo "Skipping latest/output.parquet redirect because parquet generation failed")
fi

(>&2 echo "Updating ${SPIDER_COUNT} spider redirects in S3 (50 at a time)...")
(>&2 echo "Note: R2 redirects skipped - R2 does not support website-redirect-location header")

# Create a simple command file with one S3 cp command per spider
rm -f "${SPIDER_RUN_DIR}/redirect_commands.txt"
for spider in $(uv run scrapy list)
do
    echo "uv run aws s3 cp --only-show-errors --website-redirect=\"${RUN_URL_PREFIX}/output/${spider}.geojson\" \"${SPIDER_RUN_DIR}/latest_placeholder.txt\" \"s3://${S3_BUCKET}/runs/latest/output/${spider}.geojson\"" >> "${SPIDER_RUN_DIR}/redirect_commands.txt"
done

# Run all redirect updates in parallel
xargs -P 50 -a "${SPIDER_RUN_DIR}/redirect_commands.txt" -I CMD sh -c "CMD || echo 'Failed S3 redirect' >&2"

retval=$?
if [ ! $retval -eq 0 ]; then
    (>&2 echo "Some S3 redirect updates failed (exit code ${retval})")
    # Don't exit - some failures are acceptable for redirects
fi

(>&2 echo "Done updating latest/ redirects")

if [ -z "${BUNNY_API_KEY}" ]; then
    (>&2 echo "Skipping CDN cache purge because BUNNY_API_KEY environment variable not set")
else
    curl --request GET \
         --silent \
         --url 'https://api.bunny.net/purge?url=https%3A%2F%2Falltheplaces.b-cdn.net%2Fruns%2Flatest.json&async=false' \
         --header "AccessKey: ${BUNNY_API_KEY}" \
         --header 'accept: application/json'

    retval=$?
    if [ ! $retval -eq 0 ]; then
        (>&2 echo "Failed to purge latest.json from CDN")
        exit 1
    fi

    (>&2 echo "Purged latest.json from CDN")

    curl --request GET \
         --silent \
         --url 'https://api.bunny.net/purge?url=https%3A%2F%2Falltheplaces.b-cdn.net%2Fruns%2Fhistory.json&async=false' \
         --header "AccessKey: ${BUNNY_API_KEY}" \
         --header 'accept: application/json'

    retval=$?
    if [ ! $retval -eq 0 ]; then
        (>&2 echo "Failed to purge history.json from CDN")
        exit 1
    fi

    (>&2 echo "Purged history.json from CDN")

    curl --request GET \
         --silent \
         --url 'https://api.bunny.net/purge?url=https%3A%2F%2Falltheplaces.b-cdn.net%2Fruns%2Flatest%2Foutput%2F%2A&async=false' \
         --header "AccessKey: ${BUNNY_API_KEY}" \
         --header 'accept: application/json'

    retval=$?
    if [ ! $retval -eq 0 ]; then
        (>&2 echo "Failed to purge latest/output/* from CDN")
        exit 1
    fi

    (>&2 echo "Purged latest/output/* from CDN")
fi

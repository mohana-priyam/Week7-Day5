
#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

OUTPUT="${1:-$SCRIPT_DIR/../outputs/manual_timing.txt}"

echo "Enter actual measured time in seconds."

read -r -p "Server ready: " SERVER
read -r -p "Git update: " GIT
read -r -p "Images built and stack started: " BUILD
read -r -p "Health verification: " HEALTH
read -r -p "Other setup: " OTHER

for value in "$SERVER" "$GIT" "$BUILD" "$HEALTH" "$OTHER"; do
    [[ "$value" =~ ^[0-9]+$ ]] || {
        echo "ERROR: Enter whole numbers only."
        exit 1
    }
done

TOTAL=$((SERVER + GIT + BUILD + HEALTH + OTHER))

mkdir -p "$(dirname "$OUTPUT")"

{
    echo "RAG COLD-START TIMING"
    echo "Date: $(date -Is)"
    echo "Server ready: ${SERVER}s"
    echo "Git update: ${GIT}s"
    echo "Images built and stack started: ${BUILD}s"
    echo "Health verification: ${HEALTH}s"
    echo "Other setup: ${OTHER}s"
    echo "Total cold-start: ${TOTAL}s"

    if (( TOTAL < 600 )); then
        echo "Under 10 minutes: YES"
    else
        echo "Under 10 minutes: NO"
    fi

} | tee "$OUTPUT"

echo
echo "Timing report saved to: $OUTPUT"
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
ITERATIONS="${2:-200}"

echo "Generating load against ${BASE_URL} for ${ITERATIONS} iterations..."

for i in $(seq 1 "${ITERATIONS}"); do
  curl -s -o /dev/null "${BASE_URL}/users"
  curl -s -o /dev/null "${BASE_URL}/health"
  curl -s -o /dev/null -X POST \
    -H "Content-Type: application/json" \
    -d '{"username": "load test users"}' \
    "${BASE_URL}/users"

  if (( i % 5 == 0 )); then
    curl -s -o /dev/null "${BASE_URL}/users/999999"
  fi

  if (( i % 10 == 0 )); then
    curl -s -o /dev/null "${BASE_URL}/does-not-exist"
  fi

  sleep 0.1
done

echo "Done. Give Prometheus one or two scrape intervals (~15-30s) to catch up."

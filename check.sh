set -eu
.venv/bin/uvicorn api:app --port 8163 &
pid=$!
trap 'kill "$pid"' EXIT
sleep 2
curl -fsS 'http://127.0.0.1:8163/api/vao-status?corridor=A6-IN' > real.json
cat real.json
npm test

import os
import time
import logging
from flask import Flask, jsonify
import redis
from redis.exceptions import RedisError

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

app = Flask(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_KEY = os.getenv("REDIS_KEY", "visit_count")
REDIS_CONNECT_TIMEOUT = float(os.getenv("REDIS_CONNECT_TIMEOUT", "2"))
REDIS_SOCKET_TIMEOUT = float(os.getenv("REDIS_SOCKET_TIMEOUT", "2"))

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=REDIS_CONNECT_TIMEOUT,
    socket_timeout=REDIS_SOCKET_TIMEOUT,
    health_check_interval=30,
)

def redis_is_ready():
    try:
        return redis_client.ping()
    except RedisError as exc:
        logger.warning("Redis health check failed: %s", exc.__class__.__name__)
        return False

@app.get("/")
def index():
    try:
        count = int(redis_client.get(REDIS_KEY) or 0)
        return jsonify(
            service="visit-counter-api",
            status="running",
            total_visits=count,
            endpoints=["/", "/health", "/visits"],
        ), 200
    except RedisError:
        return jsonify(service="visit-counter-api", status="degraded",
                       message="Visit storage is temporarily unavailable"), 503

@app.get("/health")
def health():
    if redis_is_ready():
        return jsonify(status="healthy", dependency="redis"), 200
    return jsonify(status="unhealthy", dependency="redis",
                   message="Redis is unavailable"), 503

@app.get("/visits")
def visits():
    try:
        count = redis_client.incr(REDIS_KEY)
        return jsonify(visits=count), 200
    except RedisError as exc:
        logger.warning("Visit counter unavailable: %s", exc.__class__.__name__)
        return jsonify(error="visit counter temporarily unavailable"), 503

if __name__ == "__main__":
    # 0.0.0.0 is required so the container port can be reached from outside.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))

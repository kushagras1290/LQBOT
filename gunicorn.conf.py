# Gunicorn configuration file
# Optimised for instant webhook response + background processing
import os

# Server socket
bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"

# Worker processes — gthread allows concurrent request handling per worker.
# Each worker has a thread pool, so background webhook processing threads
# don't block new incoming requests from being accepted.
workers = 2
worker_class = 'gthread'
threads = 4  # 4 threads per worker = 8 concurrent requests

# Timeout settings
timeout = 120  # allows slow OpenAI calls in background threads
graceful_timeout = 120
keepalive = 5

# Preload app — load once in master, fork workers.
# Cuts per-worker startup from ~10s to <1s (avoids re-importing 350KB+ bot_core).
preload_app = True

# Logging
accesslog = '-'
errorlog = '-'
loglevel = 'info'

# Process naming
proc_name = 'gempundit_whatsapp_bot'

# Restart workers periodically to prevent memory leaks
max_requests = 1000
max_requests_jitter = 50


def post_fork(server, worker):
    """Start background threads after each worker forks."""
    import app as _app

    # Only log startup config + start follow-ups in worker 0
    if worker.age == 1:
        _app.log_startup_configuration()
        _app.start_follow_up_thread()

    # Every worker pings keep-alive (idempotent, ensures service stays awake)
    _app.start_keep_alive_thread()
    server.log.info("Worker %s (age=%s): background threads started", worker.pid, worker.age)

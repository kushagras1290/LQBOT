# Gunicorn configuration file
import multiprocessing
import os

# Server socket
bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"

# Worker processes - fewer workers needed with async
workers = multiprocessing.cpu_count() + 1

# USE ASYNC WORKERS - handles many concurrent connections per worker
worker_class = 'gevent'  # or 'eventlet'

# Timeout settings
timeout = 120
graceful_timeout = 120
keepalive = 5

# Logging
accesslog = '-'
errorlog = '-'
loglevel = 'info'

# Process naming
proc_name = 'gempundit_whatsapp_bot'

# Restart workers after this many requests
max_requests = 1000
max_requests_jitter = 50

# Worker connections - NOW THIS ACTUALLY MATTERS with gevent
worker_connections = 1000  # Each worker can handle 1000 concurrent connections

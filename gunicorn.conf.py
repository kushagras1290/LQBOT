# Gunicorn configuration file
# This fixes worker timeout issues with slow API calls
import multiprocessing
import os
# Server socket
bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"
# Worker processes
# Kept low intentionally: each worker holds its own supabase httpx connection pool.
# More workers = more threads competing for the pool lock = silent deadlocks.
workers = 2
worker_class = 'sync'
# Timeout settings — must be higher than SUPABASE_POSTGREST_TIMEOUT (20s) + headroom
timeout = 60
graceful_timeout = 60
keepalive = 5
# Logging
accesslog = '-'  # Log to stdout
errorlog = '-'   # Log to stderr
loglevel = 'info'
# Process naming
proc_name = 'gempundit_whatsapp_bot'
# Restart workers after this many requests (helps with memory leaks)
max_requests = 1000
max_requests_jitter = 50
# Worker connections
worker_connections = 1000

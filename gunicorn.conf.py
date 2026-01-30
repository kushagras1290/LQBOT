# Gunicorn configuration file
# This fixes worker timeout issues with slow API calls

import multiprocessing
import os

# Server socket
bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'

# Timeout settings
timeout = 120  # 120 seconds (was 30 by default) - allows slow OpenAI calls
graceful_timeout = 120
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

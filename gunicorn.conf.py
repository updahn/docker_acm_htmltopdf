# -*- coding: utf-8 -*-

# 绑定地址和端口
bind = "0.0.0.0:80"

# 工作进程数量
workers = 2

# 工作进程类型
worker_class = "sync"

# 每个工作进程的线程数
threads = 2

# 最大客户端连接数
worker_connections = 1000

# 超时设置
timeout = 120
keepalive = 2

# 日志配置
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# 预加载应用
preload_app = True

# 最大请求数，防止内存泄露
max_requests = 1000
max_requests_jitter = 50

# 重启信号
reload = False

# PID文件
pidfile = "/tmp/gunicorn.pid"

# 临时目录
tmp_upload_dir = "/tmp"

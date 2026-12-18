#!/usr/bin/env bash
# ============================================================
# 鸟哥的无限游戏 · 一键启停脚本
# 用法：
#   ./start.sh         启动（MySQL + 网站）
#   ./start.sh stop    停止（网站 + 独立 MySQL 实例）
#   ./start.sh restart 重启
#   ./start.sh status  查看运行状态
#
# 可选环境变量：
#   BIRD_PORT=5000         网站端口
#   BIRD_MYSQL_PORT=3307   独立 MySQL 实例端口
#   BIRD_MYSQL_RUN=/tmp/bg_mysql   独立 MySQL 运行目录（socket/pid/数据）
# ============================================================
set -u

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$BASE_DIR/logs"
APP_PORT="${BIRD_PORT:-5000}"
MYSQL_PORT="${BIRD_MYSQL_PORT:-3307}"
MYSQL_BASE="/usr/local/mysql"
MYSQL_RUN="${BIRD_MYSQL_RUN:-/tmp/bg_mysql}"
MYSQL_DATA="${BIRD_MYSQL_DATA:-$MYSQL_RUN/data}"
MYSQL_PID_FILE="$MYSQL_RUN/mysql.pid"
FLASK_PID_FILE="$LOG_DIR/flask.pid"

log()  { printf '%s\n' "$*"; }

# ---------- 探测工具 ----------
port_open() {
  python3 - "$1" 2>/dev/null <<'PY'
import socket, sys
s = socket.socket()
s.settimeout(1)
try:
    s.connect(("127.0.0.1", int(sys.argv[1])))
except Exception:
    sys.exit(1)
finally:
    s.close()
PY
}

http_ok() {
  python3 - "$APP_PORT" 2>/dev/null <<'PY'
import sys, urllib.request
port = int(sys.argv[1])
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open(f"http://127.0.0.1:{port}/", timeout=8) as r:
        sys.exit(0 if r.status == 200 else 1)
except Exception:
    sys.exit(1)
PY
}

# ---------- 独立 MySQL ----------
ensure_db() {
  # 确保 birdgame 库与用户存在（仅首次初始化后需要）
  python3 - "$MYSQL_PORT" 2>/dev/null <<'PY' || true
import sys, pymysql
port = int(sys.argv[1])
try:
    c = pymysql.connect(host="127.0.0.1", port=port, user="root", password="", connect_timeout=3)
except Exception:
    sys.exit(0)
try:
    with c.cursor() as cur:
        cur.execute("CREATE DATABASE IF NOT EXISTS birdgame CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        cur.execute("CREATE USER IF NOT EXISTS 'birdgame'@'%' IDENTIFIED WITH mysql_native_password BY 'birdgame'")
        cur.execute("GRANT ALL PRIVILEGES ON birdgame.* TO 'birdgame'@'%'")
        cur.execute("FLUSH PRIVILEGES")
    c.commit()
finally:
    c.close()
PY
}

start_mysql() {
  if port_open "$MYSQL_PORT"; then
    log "[mysql] 已在 127.0.0.1:$MYSQL_PORT 运行，跳过启动"
    ensure_db
    return 0
  fi
  if [ ! -x "$MYSQL_BASE/bin/mysqld" ]; then
    log "[mysql] 未找到 $MYSQL_BASE/bin/mysqld，网站将自动降级使用 SQLite"
    return 1
  fi

  mkdir -p "$MYSQL_RUN" "$LOG_DIR"

  local user_opt=""
  [ "$(id -u)" = "0" ] && user_opt="--user=root"

  # 首次运行：初始化数据目录
  if [ ! -d "$MYSQL_DATA/mysql" ]; then
    log "[mysql] 首次启动，初始化数据目录 $MYSQL_DATA ..."
    "$MYSQL_BASE/bin/mysqld" --no-defaults --initialize-insecure \
      --datadir="$MYSQL_DATA" --basedir="$MYSQL_BASE" $user_opt \
      >> "$LOG_DIR/mysql-init.log" 2>&1 || {
      log "[mysql] 初始化失败，详见 $LOG_DIR/mysql-init.log；网站将降级 SQLite"
      return 1
    }
  fi

  # 清理上次异常退出遗留的 socket / pid，避免锁文件冲突
  rm -f "$MYSQL_RUN/mysql.sock" "$MYSQL_RUN/mysql.sock.lock" "$MYSQL_PID_FILE"

  log "[mysql] 启动独立实例（端口 $MYSQL_PORT）..."
  nohup "$MYSQL_BASE/bin/mysqld" --no-defaults \
    --datadir="$MYSQL_DATA" --basedir="$MYSQL_BASE" \
    --port="$MYSQL_PORT" --socket="$MYSQL_RUN/mysql.sock" \
    --pid-file="$MYSQL_PID_FILE" \
    --mysql-native-password=ON --mysqlx=OFF \
    --bind-address=127.0.0.1 --skip-networking=0 \
    --log-error="$LOG_DIR/mysql.err" $user_opt \
    >> "$LOG_DIR/mysql.out" 2>&1 &
  echo $! > "$LOG_DIR/mysql-launcher.pid"

  local i launcher_pid
  launcher_pid="$(cat "$LOG_DIR/mysql-launcher.pid" 2>/dev/null || echo 0)"
  # 最长等待 240 秒（首次初始化或崩溃恢复时 InnoDB 可能较慢）
  for i in $(seq 1 240); do
    if port_open "$MYSQL_PORT"; then
      log "[mysql] 已就绪 127.0.0.1:$MYSQL_PORT"
      ensure_db
      return 0
    fi
    if ! kill -0 "$launcher_pid" 2>/dev/null; then
      log "[mysql] 进程已退出，详见 $LOG_DIR/mysql.err；网站将降级 SQLite"
      return 1
    fi
    if [ $((i % 15)) -eq 0 ]; then
      log "[mysql] 启动中，等待就绪（${i}s）..."
    fi
    sleep 1
  done

  log "[mysql] 启动超时（240s），详见 $LOG_DIR/mysql.err；网站将降级 SQLite"
  return 1
}

stop_mysql() {
  local pid
  pid="$(cat "$MYSQL_PID_FILE" 2>/dev/null || true)"
  if [ -z "$pid" ]; then
    log "[mysql] 未发现运行中的独立实例（无 pid 文件）"
    return 0
  fi
  if kill -0 "$pid" 2>/dev/null; then
    # 只停本脚本管理的实例（校验命令行中的 datadir），不碰系统默认 mysqld
    if tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "datadir=$MYSQL_DATA"; then
      kill "$pid" 2>/dev/null || true
      local i
      for i in $(seq 1 30); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
      done
      if kill -0 "$pid" 2>/dev/null; then
        kill -9 "$pid" 2>/dev/null || true
      fi
      log "[mysql] 已停止（端口 $MYSQL_PORT）"
    else
      log "[mysql] pid $pid 不是本站独立实例，跳过"
    fi
  else
    log "[mysql] 未在运行（清理过期 pid）"
  fi
  rm -f "$MYSQL_PID_FILE"
}

# ---------- Flask 网站 ----------
start_flask() {
  if http_ok; then
    log "[web] 已在 http://127.0.0.1:$APP_PORT 运行，跳过启动"
    return 0
  fi

  # 依赖检查
  if ! python3 -c "import flask, pymysql, werkzeug" 2>/dev/null; then
    log "[web] 缺少 Python 依赖，请先执行：pip3 install Flask PyMySQL Werkzeug"
    return 1
  fi

  mkdir -p "$LOG_DIR"
  # 让应用的数据库端口与环境变量保持一致
  export BIRDGAME_DB_HOST="127.0.0.1"
  export BIRDGAME_DB_PORT="$MYSQL_PORT"

  log "[web] 启动网站（端口 $APP_PORT）..."
  cd "$BASE_DIR"
  nohup python3 run.py --host 127.0.0.1 --port "$APP_PORT" \
    >> "$LOG_DIR/flask.log" 2>&1 &
  echo $! > "$FLASK_PID_FILE"

  local i
  for i in $(seq 1 60); do
    if http_ok; then
      log "[web] 已就绪 http://127.0.0.1:$APP_PORT"
      return 0
    fi
    if ! kill -0 "$(cat "$FLASK_PID_FILE" 2>/dev/null || echo 0)" 2>/dev/null; then
      log "[web] 进程已退出，详见 $LOG_DIR/flask.log："
      tail -n 8 "$LOG_DIR/flask.log" 2>/dev/null || true
      return 1
    fi
    sleep 1
  done

  log "[web] 启动超时，详见 $LOG_DIR/flask.log"
  return 1
}

stop_flask() {
  local pid
  pid="$(cat "$FLASK_PID_FILE" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    if tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "run.py"; then
      kill "$pid" 2>/dev/null || true
      local i
      for i in $(seq 1 10); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
      done
      kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null || true
      log "[web] 已停止（端口 $APP_PORT）"
    else
      log "[web] pid $pid 不是本站进程，跳过"
    fi
  else
    log "[web] 未在运行"
  fi
  rm -f "$FLASK_PID_FILE"
}

status() {
  local db_state web_state
  if port_open "$MYSQL_PORT"; then db_state="运行中 (127.0.0.1:$MYSQL_PORT)"; else db_state="未运行"; fi
  if http_ok; then web_state="运行中 http://127.0.0.1:$APP_PORT"; else web_state="未运行"; fi
  log "MySQL  : $db_state"
  log "Web    : $web_state"
  if [ -f "$FLASK_PID_FILE" ]; then log "Web PID: $(cat "$FLASK_PID_FILE" 2>/dev/null)"; fi
  if [ -f "$MYSQL_PID_FILE" ]; then log "MySQL PID: $(cat "$MYSQL_PID_FILE" 2>/dev/null)"; fi
}

case "${1:-start}" in
  start)
    start_mysql || true
    start_flask
    ;;
  stop)
    stop_flask || true
    stop_mysql || true
    ;;
  restart)
    stop_flask || true
    stop_mysql || true
    sleep 1
    start_mysql || true
    start_flask
    ;;
  status)
    status
    ;;
  *)
    echo "用法: $0 [start|stop|restart|status]"
    exit 1
    ;;
esac

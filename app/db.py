# -*- coding: utf-8 -*-
"""数据库访问层：MySQL 优先，连接失败时自动降级到 SQLite 演示库。

所有页面取数只经过这一层，后续切换数据源只需改这里。
"""
import json
import os
import sqlite3
import threading
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from . import config

_DB_TYPE = None          # 'mysql' 或 'sqlite'
_SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "birdgame.sqlite3")
_init_lock = threading.Lock()


def _try_mysql():
    """尝试连接 MySQL，成功返回连接对象，否则返回 None。"""
    try:
        conn = pymysql.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
            charset=config.DB_CHARSET,
            cursorclass=DictCursor,
            connect_timeout=5,
            autocommit=False,
        )
        return conn
    except Exception as exc:  # noqa: BLE001
        print(f"[db] MySQL 连接失败，将降级到 SQLite：{exc}")
        return None


def db_type():
    return _DB_TYPE


def _sqlite_conn():
    conn = sqlite3.connect(_SQLITE_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_conn():
    """获取数据库连接，统一提交/回滚/关闭。"""
    conn = None
    try:
        if _DB_TYPE == "mysql":
            conn = pymysql.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                database=config.DB_NAME,
                charset=config.DB_CHARSET,
                cursorclass=DictCursor,
                connect_timeout=5,
                autocommit=False,
            )
        else:
            conn = _sqlite_conn()
        yield conn
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def query(sql, params=None, one=False):
    """执行查询，返回字典列表或单条字典。统一处理 %s / ? 占位符差异。"""
    params = params or ()
    with get_conn() as conn:
        if _DB_TYPE == "mysql":
            cur = conn.cursor()
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close()
        else:
            cur = conn.cursor()
            cur.execute(sql.replace("%s", "?"), params)
            rows = [dict(r) for r in cur.fetchall()]
            cur.close()
    return (rows[0] if rows else None) if one else rows


def execute(sql, params=None):
    """执行写入，返回 lastrowid 或影响行数。"""
    params = params or ()
    with get_conn() as conn:
        if _DB_TYPE == "mysql":
            cur = conn.cursor()
            cur.execute(sql, params)
            last = cur.lastrowid
            rowcount = cur.rowcount
            cur.close()
        else:
            cur = conn.cursor()
            cur.execute(sql.replace("%s", "?"), params)
            last = cur.lastrowid
            rowcount = cur.rowcount
            cur.close()
    return last if last else rowcount


def executemany(sql, seq):
    """批量写入。"""
    with get_conn() as conn:
        if _DB_TYPE == "mysql":
            cur = conn.cursor()
            cur.executemany(sql, seq)
            cur.close()
        else:
            cur = conn.cursor()
            cur.executemany(sql.replace("%s", "?"), seq)
            cur.close()


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False)


def jload(text, default=None):
    if text is None:
        return default
    if isinstance(text, (list, dict)):
        return text
    try:
        return json.loads(text)
    except Exception:
        return default


# -------------------- 建表 --------------------
MYSQL_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id VARCHAR(64) PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  nickname VARCHAR(64) NOT NULL,
  created_at VARCHAR(32) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sessions (
  token VARCHAR(128) PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  email VARCHAR(255) NOT NULL,
  login_at VARCHAR(32) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_sessions_user ON sessions(user_id);

CREATE TABLE IF NOT EXISTS admins (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(64) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS skills (
  id VARCHAR(64) PRIMARY KEY,
  slug VARCHAR(128) UNIQUE NOT NULL,
  name VARCHAR(255) NOT NULL,
  summary VARCHAR(255) NOT NULL,
  category VARCHAR(32) NOT NULL,
  agents TEXT NOT NULL,
  tags TEXT NOT NULL,
  installs INT NOT NULL DEFAULT 0,
  updated_at VARCHAR(32) NOT NULL,
  is_new TINYINT(1) NOT NULL DEFAULT 0,
  is_updated TINYINT(1) NOT NULL DEFAULT 0,
  has_scripts TINYINT(1) NOT NULL DEFAULT 0,
  author VARCHAR(128) NOT NULL,
  repo_url VARCHAR(512) NOT NULL,
  license VARCHAR(32) NOT NULL,
  description TEXT NOT NULL,
  features TEXT NOT NULL,
  usage_steps TEXT NOT NULL,
  notes TEXT,
  related_slugs TEXT NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS agent_installs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  skill_id VARCHAR(64) NOT NULL,
  agent VARCHAR(64) NOT NULL,
  command TEXT NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_agent_skill ON agent_installs(skill_id);

CREATE TABLE IF NOT EXISTS news_digests (
  id VARCHAR(64) PRIMARY KEY,
  issue_no INT NOT NULL,
  date VARCHAR(32) NOT NULL,
  title VARCHAR(255) NOT NULL,
  summary TEXT NOT NULL,
  cover_tone INT NOT NULL DEFAULT 0,
  read_minutes INT NOT NULL,
  tags TEXT NOT NULL,
  items TEXT NOT NULL,
  editor_note TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS news_flashes (
  id VARCHAR(64) PRIMARY KEY,
  time VARCHAR(16) NOT NULL,
  date VARCHAR(32) NOT NULL,
  text TEXT NOT NULL,
  source VARCHAR(128) NOT NULL,
  category VARCHAR(32) NOT NULL,
  important TINYINT(1) NOT NULL DEFAULT 0,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS news_tools (
  id VARCHAR(64) PRIMARY KEY,
  name VARCHAR(128) NOT NULL,
  tagline VARCHAR(255) NOT NULL,
  why TEXT NOT NULL,
  for_who TEXT NOT NULL,
  how_to_get TEXT NOT NULL,
  repo_url VARCHAR(512) NOT NULL,
  stars VARCHAR(32) NOT NULL,
  license VARCHAR(64) NOT NULL,
  category VARCHAR(64) NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS courses (
  slug VARCHAR(128) PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  subtitle VARCHAR(255) NOT NULL,
  cover_tone INT NOT NULL DEFAULT 0,
  level VARCHAR(16) NOT NULL,
  tags TEXT NOT NULL,
  total_minutes INT NOT NULL,
  updated_at VARCHAR(32) NOT NULL,
  instructor TEXT NOT NULL,
  description TEXT NOT NULL,
  highlights TEXT NOT NULL,
  prerequisites TEXT NOT NULL,
  outline TEXT NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tutorials (
  slug VARCHAR(128) PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  summary VARCHAR(512) NOT NULL,
  category VARCHAR(64) NOT NULL,
  difficulty VARCHAR(16) NOT NULL,
  read_minutes INT NOT NULL,
  updated_at VARCHAR(32) NOT NULL,
  cover_tone INT NOT NULL DEFAULT 0,
  toc TEXT NOT NULL,
  free_intro TEXT NOT NULL,
  blocks TEXT NOT NULL,
  related_slugs TEXT NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS favorites (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  type VARCHAR(16) NOT NULL,
  ref_id VARCHAR(128) NOT NULL,
  saved_at VARCHAR(32) NOT NULL,
  UNIQUE KEY uq_fav (user_id, type, ref_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS progress (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  course_slug VARCHAR(128) NOT NULL,
  lesson_id VARCHAR(64) NOT NULL,
  seconds INT NOT NULL DEFAULT 0,
  completed TINYINT(1) NOT NULL DEFAULT 0,
  updated_at VARCHAR(32) NOT NULL,
  UNIQUE KEY uk_progress (user_id, course_slug, lesson_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS read_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  tutorial_slug VARCHAR(128) NOT NULL,
  read_at VARCHAR(32) NOT NULL,
  UNIQUE KEY uk_read (user_id, tutorial_slug)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

import re as _re

SQLITE_SCHEMA = MYSQL_SCHEMA.replace("ENGINE=InnoDB DEFAULT CHARSET=utf8mb4", "")
SQLITE_SCHEMA = _re.sub(r"TINYINT\(\d+\)", "INTEGER", SQLITE_SCHEMA)
SQLITE_SCHEMA = _re.sub(r"INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY", "INTEGER PRIMARY KEY AUTOINCREMENT", SQLITE_SCHEMA)
SQLITE_SCHEMA = _re.sub(r"VARCHAR\(\d+\)", "TEXT", SQLITE_SCHEMA)
SQLITE_SCHEMA = _re.sub(r"UNIQUE KEY \w+ \(", "UNIQUE (", SQLITE_SCHEMA)
SQLITE_SCHEMA = _re.sub(r"CREATE INDEX (?!IF NOT EXISTS)", "CREATE INDEX IF NOT EXISTS ", SQLITE_SCHEMA)


def init_db():
    """初始化数据库：探测可用数据源并建表。"""
    global _DB_TYPE
    with _init_lock:
        conn = _try_mysql()
        if conn is not None:
            _DB_TYPE = "mysql"
            try:
                with conn.cursor() as cur:
                    for stmt in MYSQL_SCHEMA.split(";"):
                        s = stmt.strip()
                        if not s:
                            continue
                        try:
                            cur.execute(s)
                        except pymysql.err.OperationalError as exc:
                            # 索引已存在（1061/1065）等重复定义错误可安全忽略
                            if exc.args[0] not in (1061, 1065):
                                raise
                conn.commit()
                print("[db] 使用 MySQL 数据源，建表完成")
            finally:
                conn.close()
        else:
            _DB_TYPE = "sqlite"
            conn = _sqlite_conn()
            try:
                conn.executescript(SQLITE_SCHEMA)
                conn.commit()
                print("[db] 降级使用 SQLite 数据源，建表完成")
            finally:
                conn.close()

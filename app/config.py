# -*- coding: utf-8 -*-
"""站点配置：数据库连接、会话密钥、视频地址集中配置。"""
import os

# ---------------- 数据库配置 ----------------
# 优先读取环境变量，便于部署到任意 MySQL 实例；默认值指向本地演示实例。
DB_HOST = os.environ.get("BIRDGAME_DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("BIRDGAME_DB_PORT", "3307"))
DB_USER = os.environ.get("BIRDGAME_DB_USER", "birdgame")
DB_PASSWORD = os.environ.get("BIRDGAME_DB_PASSWORD", "birdgame")
DB_NAME = os.environ.get("BIRDGAME_DB_NAME", "birdgame")
DB_CHARSET = "utf8mb4"

# ---------------- Flask 配置 ----------------
SECRET_KEY = os.environ.get("BIRDGAME_SECRET_KEY", "birdgame-demo-secret-key-2026")
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 30  # 30 天

# ---------------- 管理员账号 ----------------
# 管理员账号与密码（演示用），密码在初始化时以哈希写入数据库，不存明文。
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "123¥%&887"

# ---------------- 演示验证码 ----------------
DEMO_VERIFY_CODE = "123456"
VERIFY_CODE_TTL = 60  # 获取验证码后倒计时秒数

# ---------------- 视频地址集中配置 ----------------
# 公开示例视频，按课时顺序轮换使用。替换真实视频时只需修改此数组。
VIDEO_URLS = [
    "https://media.w3.org/2010/05/sintel/trailer.mp4",
    "https://media.w3.org/2010/05/bunny/trailer.mp4",
    "https://media.w3.org/2010/05/video/movie_300.mp4",
    "https://media.w3.org/2010/05/sintel/trailer.webm",
]

# ---------------- 站点常量 ----------------
SITE_NAME = "鸟哥的无限游戏"
SITE_TAGLINE = "一场没有终点的 AI 学习游戏"

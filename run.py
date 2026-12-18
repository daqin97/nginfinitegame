# -*- coding: utf-8 -*-
"""鸟哥的无限游戏 · 启动入口。

用法：
  python run.py            # 默认 127.0.0.1:5000
  python run.py --port 8000
"""
import argparse
from app import create_app

app = create_app()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="鸟哥的无限游戏")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=args.debug, threaded=True)

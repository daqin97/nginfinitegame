# -*- coding: utf-8 -*-
"""种子数据初始化：把 app/data 下的 Python 数据写入数据库。

可重复执行：采用「存在则更新、不存在则插入」策略，保证管理后台修改过的数据不被覆盖
（通过环境变量 BIRDGAME_SKIP_SEED=1 可完全跳过）。
"""
import os
from datetime import datetime

from .. import db
from ..config import ADMIN_USERNAME, ADMIN_PASSWORD
from .skills import SKILLS, build_installs, BASE_REPO


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def seed_all(force=False):
    """写入全部演示数据。force=True 时按主键覆盖更新。"""
    if os.environ.get("BIRDGAME_SKIP_SEED") == "1":
        print("[seed] 已设置 BIRDGAME_SKIP_SEED=1，跳过种子数据")
        return

    _seed_admin()
    _seed_skills()
    try:
        from .news import DIGESTS, FLASHES, TOOLS
        _seed_news(DIGESTS, FLASHES, TOOLS)
    except ImportError as exc:
        print(f"[seed] 新闻数据暂不可用：{exc}")
    try:
        from .courses import COURSES
        _seed_courses(COURSES)
    except ImportError as exc:
        print(f"[seed] 课程数据暂不可用：{exc}")
    try:
        from .tutorials import TUTORIALS
        _seed_tutorials(TUTORIALS)
    except ImportError as exc:
        print(f"[seed] 教程数据暂不可用：{exc}")
    print("[seed] 种子数据写入完成")


def _upsert(table, pk, pkval, data):
    """简单的存在则更新实现。"""
    exists = db.query(f"SELECT 1 FROM {table} WHERE {pk} = %s", (pkval,), one=True)
    if exists:
        sets = ", ".join(f"{k} = %s" for k in data)
        db.execute(f"UPDATE {table} SET {sets} WHERE {pk} = %s", tuple(data.values()) + (pkval,))
    else:
        cols = ", ".join(data.keys())
        ph = ", ".join(["%s"] * len(data))
        db.execute(f"INSERT INTO {table} ({cols}) VALUES ({ph})", tuple(data.values()))


def _seed_admin():
    from werkzeug.security import generate_password_hash
    row = db.query("SELECT id FROM admins WHERE username = %s", (ADMIN_USERNAME,), one=True)
    if not row:
        db.execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            (ADMIN_USERNAME, generate_password_hash(ADMIN_PASSWORD)),
        )
        print(f"[seed] 管理员账号已创建：{ADMIN_USERNAME}")
    else:
        # 确保密码哈希与配置一致（便于改配置后重置）
        from werkzeug.security import check_password_hash
        stored = db.query("SELECT password_hash FROM admins WHERE username = %s", (ADMIN_USERNAME,), one=True)
        if stored and not check_password_hash(stored["password_hash"], ADMIN_PASSWORD):
            db.execute("UPDATE admins SET password_hash = %s WHERE username = %s",
                       (generate_password_hash(ADMIN_PASSWORD), ADMIN_USERNAME))


def _seed_skills():
    for i, s in enumerate(SKILLS):
        data = {
            "id": s["id"], "slug": s["slug"], "name": s["name"], "summary": s["summary"],
            "category": s["category"], "agents": db.jdump(s["agents"]), "tags": db.jdump(s["tags"]),
            "installs": s["installs"], "updated_at": s["updatedAt"],
            "is_new": int(s.get("isNew", False)), "is_updated": int(s.get("isUpdated", False)),
            "has_scripts": int(s.get("hasScripts", False)),
            "author": s["author"], "repo_url": s["repoUrl"],
            "license": s["license"], "description": db.jdump(s["description"]),
            "features": db.jdump(s["features"]), "usage_steps": db.jdump(s["usageSteps"]),
            "notes": s.get("notes", ""), "related_slugs": db.jdump(s["relatedSkillSlugs"]),
            "sort_order": i,
        }
        _upsert("skills", "slug", s["slug"], data)
        # 安装命令：先删后插，保证与 agents 定义一致
        db.execute("DELETE FROM agent_installs WHERE skill_id = %s", (s["id"],))
        installs = build_installs(s["agents"], s.get("repoUrl", "").rsplit("/", 1)[-1] and BASE_REPO)
        for ins in installs:
            db.execute(
                "INSERT INTO agent_installs (skill_id, agent, command) VALUES (%s, %s, %s)",
                (s["id"], ins["agent"], ins["command"]),
            )
    print(f"[seed] Skill 写入 {len(SKILLS)} 条")


def _seed_news(digests, flashes, tools):
    for d in digests:
        _upsert("news_digests", "id", d["id"], {
            "id": d["id"], "issue_no": d["issueNo"], "date": d["date"], "title": d["title"],
            "summary": d["summary"], "cover_tone": d["coverTone"], "read_minutes": d["readMinutes"],
            "tags": db.jdump(d["tags"]), "items": db.jdump(d["items"]), "editor_note": d.get("editorNote", ""),
        })
    for i, f in enumerate(flashes):
        _upsert("news_flashes", "id", f["id"], {
            "id": f["id"], "time": f["time"], "date": f["date"], "text": f["text"],
            "source": f["source"], "category": f["category"], "important": int(f.get("important", False)),
            "sort_order": i,
        })
    for i, t in enumerate(tools):
        _upsert("news_tools", "id", t["id"], {
            "id": t["id"], "name": t["name"], "tagline": t["tagline"], "why": t["why"],
            "for_who": t["forWho"], "how_to_get": t["howToGet"], "repo_url": t["repoUrl"],
            "stars": t["stars"], "license": t["license"], "category": t["category"], "sort_order": i,
        })
    print(f"[seed] 日报 {len(digests)} / 快讯 {len(flashes)} / 工具 {len(tools)} 写入")


def _seed_courses(courses):
    for i, c in enumerate(courses):
        _upsert("courses", "slug", c["slug"], {
            "slug": c["slug"], "title": c["title"], "subtitle": c["subtitle"],
            "cover_tone": c["coverTone"], "level": c["level"], "tags": db.jdump(c["tags"]),
            "total_minutes": c["totalMinutes"], "updated_at": c["updatedAt"],
            "instructor": db.jdump(c["instructor"]), "description": db.jdump(c["description"]),
            "highlights": db.jdump(c["highlights"]), "prerequisites": db.jdump(c["prerequisites"]),
            "outline": db.jdump(c["outline"]), "sort_order": i,
        })
    print(f"[seed] 课程写入 {len(courses)} 条")


def _seed_tutorials(tutorials):
    for i, t in enumerate(tutorials):
        _upsert("tutorials", "slug", t["slug"], {
            "slug": t["slug"], "title": t["title"], "summary": t["summary"],
            "category": t["category"], "difficulty": t["difficulty"],
            "read_minutes": t["readMinutes"], "updated_at": t["updatedAt"],
            "cover_tone": t["coverTone"], "toc": db.jdump(t["toc"]),
            "free_intro": db.jdump(t["freeIntro"]), "blocks": db.jdump(t["blocks"]),
            "related_slugs": db.jdump(t["relatedSlugs"]), "sort_order": i,
        })
    print(f"[seed] 教程写入 {len(tutorials)} 条")

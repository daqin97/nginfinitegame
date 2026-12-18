# -*- coding: utf-8 -*-
"""数据仓储层：页面取数的唯一入口，负责把数据库行还原成结构化对象。"""
from . import db


# -------------------- Skill --------------------
def _skill_from_row(row):
    if not row:
        return None
    return {
        "id": row["id"], "slug": row["slug"], "name": row["name"], "summary": row["summary"],
        "category": row["category"], "agents": db.jload(row["agents"], []),
        "tags": db.jload(row["tags"], []), "installs": row["installs"],
        "updatedAt": row["updated_at"], "isNew": bool(row["is_new"]),
        "isUpdated": bool(row["is_updated"]), "hasScripts": bool(row["has_scripts"]),
        "author": row["author"], "repoUrl": row["repo_url"], "license": row["license"],
        "description": db.jload(row["description"], []),
        "features": db.jload(row["features"], []),
        "usageSteps": db.jload(row["usage_steps"], []),
        "notes": row["notes"], "relatedSkillSlugs": db.jload(row["related_slugs"], []),
    }


SKILL_CATEGORIES = ["编码", "文档", "数据", "设计", "运维", "安全", "写作", "效率"]
AGENTS = ["Claude Code", "Codex", "WorkBuddy", "CodeBuddy", "Cursor", "ZCode", "Gemini CLI"]
SKILL_SORTS = {
    "recommended": "is_new DESC, installs DESC",
    "updated": "updated_at DESC",
    "installs": "installs DESC",
    "newest": "sort_order DESC",
}


def list_skills(q="", cat="", agent="", sort="recommended"):
    where, params = [], []
    if q:
        like = f"%{q}%"
        where.append("(name LIKE %s OR summary LIKE %s OR tags LIKE %s OR description LIKE %s)")
        params += [like, like, like, like]
    if cat in SKILL_CATEGORIES:
        where.append("category = %s")
        params.append(cat)
    if agent in AGENTS:
        where.append("agents LIKE %s")
        params.append(f"%{agent}%")
    sql = "SELECT * FROM skills"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY " + SKILL_SORTS.get(sort, SKILL_SORTS["recommended"])
    rows = db.query(sql, tuple(params))
    return [_skill_from_row(r) for r in rows]


def get_skill(slug):
    return _skill_from_row(db.query("SELECT * FROM skills WHERE slug = %s", (slug,), one=True))


def skill_installs(skill_id):
    rows = db.query("SELECT agent, command FROM agent_installs WHERE skill_id = %s", (skill_id,))
    return [{"agent": r["agent"], "command": r["command"]} for r in rows]


def related_skills(slugs):
    result = []
    for s in slugs:
        row = get_skill(s)
        if row:
            result.append(row)
    return result


# -------------------- News --------------------
def _digest_from_row(row):
    return {
        "id": row["id"], "issueNo": row["issue_no"], "date": row["date"], "title": row["title"],
        "summary": row["summary"], "coverTone": row["cover_tone"],
        "readMinutes": row["read_minutes"], "tags": db.jload(row["tags"], []),
        "items": db.jload(row["items"], []), "editorNote": row["editor_note"],
    }


def list_digests(q="", cat=""):
    rows = db.query("SELECT * FROM news_digests ORDER BY date DESC, issue_no DESC")
    result = [_digest_from_row(r) for r in rows]
    if cat:
        result = [d for d in result if any(i.get("category") == cat for i in d["items"])]
    if q:
        q = q.lower()
        result = [d for d in result if q in d["title"].lower() or q in d["summary"].lower()
                  or any(q in i.get("title", "").lower() for i in d["items"])]
    return result


def get_digest(digest_id):
    return _digest_from_row(db.query("SELECT * FROM news_digests WHERE id = %s", (digest_id,), one=True))


def digest_neighbors(digest_id):
    rows = db.query("SELECT id, title, issue_no FROM news_digests ORDER BY date DESC, issue_no DESC")
    ids = [r["id"] for r in rows]
    idx = ids.index(digest_id) if digest_id in ids else -1
    prev = _digest_brief(rows[idx - 1]) if idx > 0 else None
    nxt = _digest_brief(rows[idx + 1]) if 0 <= idx < len(rows) - 1 else None
    return prev, nxt


def _digest_brief(row):
    return {"id": row["id"], "title": row["title"], "issueNo": row["issue_no"]}


def list_flashes():
    rows = db.query("SELECT * FROM news_flashes ORDER BY date DESC, time DESC, sort_order ASC")
    return [{
        "id": r["id"], "time": r["time"], "date": r["date"], "text": r["text"],
        "source": r["source"], "category": r["category"], "important": bool(r["important"]),
    } for r in rows]


def list_tools():
    rows = db.query("SELECT * FROM news_tools ORDER BY sort_order ASC")
    return [{
        "id": r["id"], "name": r["name"], "tagline": r["tagline"], "why": r["why"],
        "forWho": r["for_who"], "howToGet": r["how_to_get"], "repoUrl": r["repo_url"],
        "stars": r["stars"], "license": r["license"], "category": r["category"],
    } for r in rows]


# -------------------- Course --------------------
def _course_from_row(row, with_outline=True):
    if not row:
        return None
    outline = db.jload(row["outline"], [])
    lessons = [l for ch in outline for l in ch["lessons"]]
    c = {
        "slug": row["slug"], "title": row["title"], "subtitle": row["subtitle"],
        "coverTone": row["cover_tone"], "level": row["level"],
        "tags": db.jload(row["tags"], []), "totalMinutes": row["total_minutes"],
        "updatedAt": row["updated_at"], "instructor": db.jload(row["instructor"], {}),
        "description": db.jload(row["description"], []),
        "highlights": db.jload(row["highlights"], []),
        "prerequisites": db.jload(row["prerequisites"], []),
        "outline": outline, "lessonCount": len(lessons),
    }
    return c


def list_courses(level="", tag="", q=""):
    rows = db.query("SELECT * FROM courses ORDER BY sort_order ASC")
    result = [_course_from_row(r) for r in rows]
    if level in ("入门", "进阶"):
        result = [c for c in result if c["level"] == level]
    if tag:
        result = [c for c in result if tag in c["tags"]]
    if q:
        q = q.lower()
        result = [c for c in result if q in c["title"].lower() or q in c["subtitle"].lower()
                  or any(q in t.lower() for t in c["tags"])]
    return result


def all_course_tags():
    rows = db.query("SELECT tags FROM courses")
    tags = set()
    for r in rows:
        tags.update(db.jload(r["tags"], []))
    return sorted(tags)


def get_course(slug):
    return _course_from_row(db.query("SELECT * FROM courses WHERE slug = %s", (slug,), one=True))


def find_lesson(course, lesson_id):
    for ch in course["outline"]:
        for l in ch["lessons"]:
            if l["id"] == lesson_id:
                return l
    return None


def all_lessons(course):
    return [l for ch in course["outline"] for l in ch["lessons"]]


def lesson_index(course, lesson_id):
    lessons = all_lessons(course)
    for i, l in enumerate(lessons):
        if l["id"] == lesson_id:
            return i
    return -1


# -------------------- Tutorial --------------------
def _tutorial_from_row(row, full=True):
    t = {
        "slug": row["slug"], "title": row["title"], "summary": row["summary"],
        "category": row["category"], "difficulty": row["difficulty"],
        "readMinutes": row["read_minutes"], "updatedAt": row["updated_at"],
        "coverTone": row["cover_tone"], "toc": db.jload(row["toc"], []),
        "freeIntro": db.jload(row["free_intro"], []),
        "relatedSlugs": db.jload(row["related_slugs"], []),
    }
    if full:
        t["blocks"] = db.jload(row["blocks"], [])
    return t


def list_tutorials(cat="", difficulty="", q=""):
    rows = db.query("SELECT * FROM tutorials ORDER BY sort_order ASC")
    result = [_course_from_row_tut(r) for r in rows]
    if cat:
        result = [t for t in result if t["category"] == cat]
    if difficulty in ("入门", "进阶"):
        result = [t for t in result if t["difficulty"] == difficulty]
    if q:
        q = q.lower()
        result = [t for t in result if q in t["title"].lower() or q in t["summary"].lower()]
    return result


def _course_from_row_tut(row):
    return {
        "slug": row["slug"], "title": row["title"], "summary": row["summary"],
        "category": row["category"], "difficulty": row["difficulty"],
        "readMinutes": row["read_minutes"], "updatedAt": row["updated_at"],
        "coverTone": row["cover_tone"],
    }


def get_tutorial(slug, with_blocks=True):
    row = db.query("SELECT * FROM tutorials WHERE slug = %s", (slug,), one=True)
    if not row:
        return None
    t = {
        "slug": row["slug"], "title": row["title"], "summary": row["summary"],
        "category": row["category"], "difficulty": row["difficulty"],
        "readMinutes": row["read_minutes"], "updatedAt": row["updated_at"],
        "coverTone": row["cover_tone"], "toc": db.jload(row["toc"], []),
        "freeIntro": db.jload(row["free_intro"], []),
        "relatedSlugs": db.jload(row["related_slugs"], []),
    }
    t["blocks"] = db.jload(row["blocks"], []) if with_blocks else None
    return t


def get_tutorial_blocks(slug):
    row = db.query("SELECT blocks FROM tutorials WHERE slug = %s", (slug,), one=True)
    return db.jload(row["blocks"], []) if row else []


TUTORIAL_CATEGORIES = ["Claude Code", "Codex", "Gemini", "客户端接入", "提示词", "工作流"]


# -------------------- 个人数据 --------------------
def get_progress(user_id):
    rows = db.query("SELECT * FROM progress WHERE user_id = %s", (user_id,))
    return [{
        "courseSlug": r["course_slug"], "lessonId": r["lesson_id"], "seconds": r["seconds"],
        "completed": bool(r["completed"]), "updatedAt": r["updated_at"],
    } for r in rows]


def save_progress(user_id, course_slug, lesson_id, seconds, completed):
    now = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    existing = db.query(
        "SELECT id FROM progress WHERE user_id = %s AND course_slug = %s AND lesson_id = %s",
        (user_id, course_slug, lesson_id), one=True)
    if existing:
        db.execute(
            "UPDATE progress SET seconds = %s, completed = %s, updated_at = %s WHERE user_id = %s AND course_slug = %s AND lesson_id = %s",
            (int(seconds), int(bool(completed)), now, user_id, course_slug, lesson_id))
    else:
        db.execute(
            "INSERT INTO progress (user_id, course_slug, lesson_id, seconds, completed, updated_at) VALUES (%s,%s,%s,%s,%s,%s)",
            (user_id, course_slug, lesson_id, int(seconds), int(bool(completed)), now))


def get_favorites(user_id, ftype=None):
    sql = "SELECT type, ref_id, saved_at FROM favorites WHERE user_id = %s"
    params = [user_id]
    if ftype:
        sql += " AND type = %s"
        params.append(ftype)
    rows = db.query(sql + " ORDER BY saved_at DESC", tuple(params))
    return [{"type": r["type"], "id": r["ref_id"], "savedAt": r["saved_at"]} for r in rows]


def toggle_favorite(user_id, ftype, ref_id):
    """切换收藏，返回 (是否已收藏, 动作)。"""
    exists = db.query("SELECT 1 FROM favorites WHERE user_id=%s AND type=%s AND ref_id=%s",
                      (user_id, ftype, ref_id), one=True)
    if exists:
        db.execute("DELETE FROM favorites WHERE user_id=%s AND type=%s AND ref_id=%s",
                   (user_id, ftype, ref_id))
        return False, "removed"
    now = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.execute("INSERT INTO favorites (user_id,type,ref_id,saved_at) VALUES (%s,%s,%s,%s)",
               (user_id, ftype, ref_id, now))
    return True, "added"


def is_favorite(user_id, ftype, ref_id):
    if not user_id:
        return False
    return bool(db.query("SELECT 1 FROM favorites WHERE user_id=%s AND type=%s AND ref_id=%s",
                         (user_id, ftype, ref_id), one=True))


def get_reads(user_id):
    rows = db.query("SELECT tutorial_slug, read_at FROM read_records WHERE user_id = %s ORDER BY read_at DESC", (user_id,))
    return [{"slug": r["tutorial_slug"], "readAt": r["read_at"]} for r in rows]


def mark_read(user_id, slug):
    exists = db.query("SELECT 1 FROM read_records WHERE user_id=%s AND tutorial_slug=%s", (user_id, slug), one=True)
    if exists:
        return False
    now = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.execute("INSERT INTO read_records (user_id,tutorial_slug,read_at) VALUES (%s,%s,%s)", (user_id, slug, now))
    return True


def user_stats(user_id):
    progress = db.query("SELECT course_slug, lesson_id, completed FROM progress WHERE user_id=%s", (user_id,))
    completed_lessons = sum(1 for p in progress if p["completed"])
    courses = set(p["course_slug"] for p in progress)
    finished_courses = 0
    for slug in courses:
        c = get_course(slug)
        if not c:
            continue
        done_ids = set(p["lesson_id"] for p in progress if p["course_slug"] == slug and p["completed"])
        all_ids = set(l["id"] for ch in c["outline"] for l in ch["lessons"])
        if all_ids and all_ids.issubset(done_ids):
            finished_courses += 1
    fav_count = len(db.query("SELECT 1 FROM favorites WHERE user_id=%s", (user_id,)))
    return {
        "completedLessons": completed_lessons, "finishedCourses": finished_courses,
        "favorites": fav_count, "learningCourses": len(courses),
    }

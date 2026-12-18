# -*- coding: utf-8 -*-
"""站点路由与接口。"""
import os
import re
import secrets
import uuid
from datetime import datetime
from urllib.parse import urlparse

from flask import (
    Blueprint, render_template, request, redirect, url_for, session,
    jsonify, g, abort,
)
from werkzeug.security import check_password_hash

from . import db, config, repository as repo

bp = Blueprint("main", __name__)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# -------------------- 认证与全局上下文 --------------------
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    if not hasattr(g, "_current_user"):
        g._current_user = db.query(
            "SELECT id, email, nickname, created_at FROM users WHERE id = %s", (uid,), one=True)
    return g._current_user


def is_admin():
    return bool(session.get("admin_id"))


def safe_redirect(target, default="/"):
    """校验 redirect 为站内相对路径，拒绝 // 与协议 url。"""
    if not target:
        return default
    if target.startswith("//") or target.startswith("/\\"):
        return default
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return default
    if not target.startswith("/"):
        return default
    return target


@bp.before_app_request
def load_user():
    g.user = current_user()
    g.is_admin = is_admin()


@bp.app_context_processor
def inject_globals():
    return {
        "user": getattr(g, "user", None),
        "is_admin": getattr(g, "is_admin", False),
        "site_name": config.SITE_NAME,
    }


def login_required_api(fn):
    """API 用：未登录返回 401 JSON。"""
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not getattr(g, "user", None):
            return jsonify({"ok": False, "error": "need_login"}), 401
        return fn(*args, **kwargs)

    return wrapper


# -------------------- 通用分页 --------------------
def paginate(items, page, size):
    start = (page - 1) * size
    return items[start:start + size]


# ================================================================
# 首页
# ================================================================
@bp.route("/")
def home():
    skills = repo.list_skills()
    featured_skills = sorted(skills, key=lambda s: (not s["isNew"], -s["installs"]))[:4]
    for s in featured_skills:
        cmds = repo.skill_installs(s["id"])
        s["installCmd"] = cmds[0]["command"] if cmds else f"npx skills add birdgame/skills --agent claude-code"
    digests = repo.list_digests()
    flashes = repo.list_flashes()
    courses = repo.list_courses()
    hot_courses = sorted(courses, key=lambda c: c["totalMinutes"])[:3]
    tutorials = repo.list_tutorials()
    hot_tutorials = tutorials[:3]
    stats = {
        "skills": len(skills), "digests": len(digests),
        "courses": len(courses), "tutorials": len(tutorials),
    }
    return render_template(
        "home.html", title="首页", active="home",
        featured_skills=featured_skills, top_digest=digests[0] if digests else None,
        flashes=flashes[:5], hot_courses=hot_courses, hot_tutorials=hot_tutorials,
        stats=stats,
    )


# ================================================================
# Skill 库
# ================================================================
@bp.route("/skills")
def skills():
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "").strip()
    agent = request.args.get("agent", "").strip()
    sort = request.args.get("sort", "recommended").strip()
    all_items = repo.list_skills(q, cat, agent, sort)
    page = max(1, int(request.args.get("page", 1) or 1))
    shown = paginate(all_items, page, 9)
    installs_map = {}
    if getattr(g, "user", None):
        favs = repo.get_favorites(g.user["id"], "skill")
        installs_map = {f["id"]: True for f in favs}
    return render_template(
        "skills.html", title="Skill 库", active="skills",
        skills=shown, total=len(all_items), shown_count=len(shown),
        q=q, cat=cat, agent=agent, sort=sort, page=page,
        categories=repo.SKILL_CATEGORIES, agents=repo.AGENTS,
        fav_set=installs_map,
    )


@bp.route("/skills/<slug>")
def skill_detail(slug):
    skill = repo.get_skill(slug)
    if not skill:
        return render_template("not_found.html", title="未找到", message="这个 Skill 不存在或已下线。"), 404
    installs = repo.skill_installs(skill["id"])
    related = repo.related_skills(skill["relatedSkillSlugs"])[:3]
    faved = repo.is_favorite(g.user["id"], "skill", skill["id"]) if getattr(g, "user", None) else False
    return render_template(
        "skill_detail.html", title=skill["name"], active="skills",
        skill=skill, installs=installs, related=related, faved=faved,
    )


# ================================================================
# JoJo News
# ================================================================
@bp.route("/news")
def news():
    tab = request.args.get("tab", "digest")
    if tab not in ("digest", "flash", "tools"):
        tab = "digest"
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "").strip()
    digests = repo.list_digests(q, cat) if tab == "digest" else []
    flashes = repo.list_flashes() if tab == "flash" else []
    tools = repo.list_tools() if tab == "tools" else []
    fav_set = {}
    if getattr(g, "user", None):
        fav_set = {f["id"]: True for f in repo.get_favorites(g.user["id"], "news")}
    return render_template(
        "news.html", title="JoJo News", active="news",
        tab=tab, q=q, cat=cat, digests=digests, flashes=flashes, tools=tools,
        categories=["模型", "工具", "研究", "出海", "成长"], fav_set=fav_set,
    )


@bp.route("/news/<digest_id>")
def news_detail(digest_id):
    digest = repo.get_digest(digest_id)
    if not digest:
        return render_template("not_found.html", title="未找到", message="这期日报不存在。"), 404
    prev_d, next_d = repo.digest_neighbors(digest_id)
    faved = repo.is_favorite(g.user["id"], "news", digest["id"]) if getattr(g, "user", None) else False
    return render_template(
        "news_detail.html", title=digest["title"], active="news",
        digest=digest, prev=prev_d, next=next_d, faved=faved,
    )


# ================================================================
# JoJo 学院
# ================================================================
@bp.route("/academy")
def academy():
    level = request.args.get("level", "").strip()
    tag = request.args.get("tag", "").strip()
    q = request.args.get("q", "").strip()
    courses = repo.list_courses(level, tag, q)
    return render_template(
        "academy.html", title="JoJo 学院", active="academy",
        courses=courses, levels=["入门", "进阶"], tags=repo.all_course_tags(),
        level=level, tag=tag, q=q,
    )


@bp.route("/academy/<slug>")
def course_detail(slug):
    course = repo.get_course(slug)
    if not course:
        return render_template("not_found.html", title="未找到", message="这门课程不存在。"), 404
    progress = {}
    if getattr(g, "user", None):
        rows = repo.get_progress(g.user["id"]) if hasattr(repo, "get_progress") else []
        progress = {p["lessonId"]: p for p in rows if p["courseSlug"] == slug}
    done_count = sum(1 for p in progress.values() if p.get("completed"))
    all_lessons = repo.all_lessons(course)
    percent = round(done_count / len(all_lessons) * 100) if all_lessons else 0
    finished = done_count == len(all_lessons) and len(all_lessons) > 0
    first_lesson = all_lessons[0]["id"] if all_lessons else None
    # 继续学习定位
    continue_lesson = first_lesson
    for l in all_lessons:
        p = progress.get(l["id"])
        if not p or not p.get("completed"):
            continue_lesson = l["id"]
            break
    else:
        continue_lesson = first_lesson
    faved = repo.is_favorite(g.user["id"], "course", course["slug"]) if getattr(g, "user", None) else False
    return render_template(
        "course_detail.html", title=course["title"], active="academy",
        course=course, progress=progress, percent=percent, finished=finished,
        continue_lesson=continue_lesson, all_lessons=all_lessons, faved=faved,
    )


@bp.route("/learn/<course_slug>/<lesson_id>")
def learn(course_slug, lesson_id):
    if not getattr(g, "user", None):
        target = f"/learn/{course_slug}/{lesson_id}"
        return redirect("/login?redirect=" + _enc(target))
    course = repo.get_course(course_slug)
    if not course:
        return render_template("not_found.html", title="未找到", message="课程不存在。"), 404
    lessons = repo.all_lessons(course)
    lesson = repo.find_lesson(course, lesson_id)
    if not lesson:
        return redirect(f"/learn/{course_slug}/{lessons[0]['id']}")
    idx = next(i for i, l in enumerate(lessons) if l["id"] == lesson_id)
    prev_lesson = lessons[idx - 1] if idx > 0 else None
    next_lesson = lessons[idx + 1] if idx < len(lessons) - 1 else None
    progress_rows = repo.get_progress(g.user["id"])
    progress = {p["lessonId"]: p for p in progress_rows if p["courseSlug"] == course_slug}
    done_count = sum(1 for p in progress.values() if p.get("completed"))
    percent = round(done_count / len(lessons) * 100) if lessons else 0
    finished = done_count == len(lessons) and len(lessons) > 0
    resume_seconds = 0
    p = progress.get(lesson_id)
    if p:
        duration = lesson["durationSec"]
        if duration - p["seconds"] > 5:
            resume_seconds = p["seconds"]
    return render_template(
        "learn.html", title=f"{lesson['title']} · {course['title']}", active="academy",
        course=course, lesson=lesson, lessons=lessons,
        prev_lesson=prev_lesson, next_lesson=next_lesson,
        progress=progress, done_count=done_count, percent=percent,
        finished=finished, resume_seconds=resume_seconds,
    )


def _enc(s):
    from urllib.parse import quote
    return quote(s, safe="")


# ================================================================
# AI 教程
# ================================================================
@bp.route("/tutorials")
def tutorials():
    cat = request.args.get("cat", "").strip()
    difficulty = request.args.get("difficulty", "").strip()
    q = request.args.get("q", "").strip()
    unread_only = request.args.get("unread") == "1" and bool(getattr(g, "user", None))
    all_items = repo.list_tutorials(cat, difficulty, q)
    read_set = set()
    if getattr(g, "user", None):
        read_set = {r["slug"] for r in repo.get_reads(g.user["id"])}
    if unread_only:
        all_items = [t for t in all_items if t["slug"] not in read_set]
    fav_set = {}
    if getattr(g, "user", None):
        fav_set = {f["id"]: True for f in repo.get_favorites(g.user["id"], "tutorial")}
    return render_template(
        "tutorials.html", title="AI 教程", active="tutorials",
        tutorials=all_items, categories=repo.TUTORIAL_CATEGORIES,
        cat=cat, difficulty=difficulty, q=q, unread_only=unread_only,
        read_set=read_set, fav_set=fav_set,
    )


@bp.route("/tutorials/<slug>")
def tutorial_detail(slug):
    logged = bool(getattr(g, "user", None))
    tutorial = repo.get_tutorial(slug, with_blocks=logged)
    if not tutorial:
        return render_template("not_found.html", title="未找到", message="这篇教程不存在。"), 404
    read_set = set()
    faved = False
    if logged:
        read_set = {r["slug"] for r in repo.get_reads(g.user["id"])}
        faved = repo.is_favorite(g.user["id"], "tutorial", tutorial["slug"])
    related = [repo.get_tutorial(s, with_blocks=False) for s in tutorial["relatedSlugs"]]
    related = [t for t in related if t]
    return render_template(
        "tutorial_detail.html", title=tutorial["title"], active="tutorials",
        tutorial=tutorial, logged=logged, is_read=tutorial["slug"] in read_set,
        faved=faved, related=related,
    )


# ================================================================
# 登录 / 注册
# ================================================================
@bp.route("/login", methods=["GET", "POST"])
def login():
    if getattr(g, "user", None):
        target = safe_redirect(request.args.get("redirect", ""), "/")
        return redirect(target)
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        email = (data.get("email") or "").strip().lower()
        code = (data.get("code") or "").strip()
        errors = {}
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            errors["email"] = "请输入有效的邮箱地址"
        if not re.match(r"^\d{6}$", code):
            errors["code"] = "请输入 6 位数字验证码"
        elif code != config.DEMO_VERIFY_CODE:
            errors["code"] = "验证码不正确，演示环境请输入 123456"
        if errors:
            return jsonify({"ok": False, "errors": errors}), 400

        # 未注册邮箱自动创建账号
        user = db.query("SELECT * FROM users WHERE email = %s", (email,), one=True)
        is_new = False
        if not user:
            prefix = re.sub(r"<[^>]*>", "", email.split("@")[0])[:4] or "玩家"
            prefix = re.sub(r"[^\w\u4e00-\u9fa5]", "", prefix) or "玩家"
            nickname = f"玩家{prefix}"
            uid = "u_" + uuid.uuid4().hex[:16]
            db.execute("INSERT INTO users (id,email,nickname,created_at) VALUES (%s,%s,%s,%s)",
                       (uid, email, nickname, now_str()))
            user = db.query("SELECT * FROM users WHERE id = %s", (uid,), one=True)
            is_new = True

        token = secrets.token_urlsafe(32)
        db.execute("INSERT INTO sessions (token,user_id,email,login_at) VALUES (%s,%s,%s,%s)",
                   (token, user["id"], email, now_str()))
        session.permanent = True
        session["user_id"] = user["id"]
        session["token"] = token
        g.user = user
        target = safe_redirect(data.get("redirect") or request.args.get("redirect", ""), "/")
        return jsonify({
            "ok": True, "redirect": target, "isNew": is_new,
            "nickname": user["nickname"],
        })

    return render_template("login.html", title="登录 / 注册", redirect=request.args.get("redirect", ""))


@bp.route("/api/verify-code", methods=["POST"])
def verify_code():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"ok": False, "error": "请输入有效的邮箱地址"}), 400
    session["verify_email"] = email
    return jsonify({"ok": True, "ttl": config.VERIFY_CODE_TTL, "code": config.DEMO_VERIFY_CODE})


@bp.route("/logout", methods=["POST", "GET"])
def logout():
    token = session.get("token")
    if token:
        db.execute("DELETE FROM sessions WHERE token = %s", (token,))
    session.clear()
    return redirect("/")


# ================================================================
# 个人中心
# ================================================================
@bp.route("/me")
def me():
    user = getattr(g, "user", None)
    if not user:
        return redirect("/login?redirect=" + _enc("/me"))
    tab = request.args.get("tab", "learning")
    if tab not in ("learning", "favorites", "account"):
        tab = "learning"
    stats = repo.user_stats(user["id"])
    progress = repo.get_progress(user["id"])
    courses_map = {}
    for p in progress:
        courses_map.setdefault(p["courseSlug"], []).append(p)
    learning = []
    finished = []
    all_courses = repo.list_courses()
    course_lookup = {c["slug"]: c for c in all_courses}
    for slug, plist in courses_map.items():
        c = course_lookup.get(slug)
        if not c:
            continue
        lessons = repo.all_lessons(c)
        done_ids = set(p["lessonId"] for p in plist if p["completed"])
        percent = round(len(done_ids) / len(lessons) * 100) if lessons else 0
        is_finished = len(lessons) > 0 and lessons and all(l["id"] in done_ids for l in lessons)
        # 上次学到
        last = None
        for l in lessons:
            if l["id"] not in done_ids:
                last = l
                break
        if last is None and lessons:
            last = lessons[-1]
        item = {
            "course": c, "percent": percent, "done": len(done_ids), "total": len(lessons),
            "last": last, "finished": is_finished,
        }
        (finished if is_finished else learning).append(item)

    reads = repo.get_reads(user["id"])
    read_items = []
    for r in reads:
        t = repo.get_tutorial(r["slug"], with_blocks=False)
        if t:
            read_items.append({"title": t["title"], "slug": t["slug"], "readAt": r["readAt"]})

    favs = repo.get_favorites(user["id"])
    fav_items = []
    for f in favs:
        item = None
        title = ""
        if f["type"] == "skill":
            s = repo.get_skill(f["id"])
            if s:
                item, title = s["slug"], s["name"]
        elif f["type"] == "news":
            d = repo.get_digest(f["id"])
            if d:
                item, title = d["id"], d["title"]
        elif f["type"] == "course":
            c = repo.get_course(f["id"])
            if c:
                item, title = c["slug"], c["title"]
        elif f["type"] == "tutorial":
            t = repo.get_tutorial(f["id"], with_blocks=False)
            if t:
                item, title = t["slug"], t["title"]
        if item:
            fav_items.append({"type": f["type"], "id": f["id"], "title": title, "savedAt": f["savedAt"]})

    joined_days = 1
    try:
        created = datetime.strptime(user["created_at"][:10], "%Y-%m-%d")
        joined_days = max(1, (datetime.now() - created).days + 1)
    except Exception:
        pass

    level, level_name, exp, exp_need = calc_level(stats["completedLessons"])

    return render_template(
        "me.html", title="个人中心", active="me", tab=tab,
        stats=stats, learning=learning, finished=finished, read_items=read_items,
        fav_items=fav_items, fav_types=["全部", "skill", "news", "course", "tutorial"],
        joined_days=joined_days, level=level, level_name=level_name,
        exp=exp, exp_need=exp_need,
    )


# 等级规则（经验=完成课时数）
LEVEL_RULES = [
    (0, 1, "初入星河"), (3, 2, "点亮星轨"), (6, 3, "羽翼渐丰"),
    (10, 4, "穿越星云"), (15, 5, "无尽旅者"), (22, 6, "星空引路人"),
]


def calc_level(exp):
    level, name, base = 1, "初入星河", 0
    for threshold, lv, nm in LEVEL_RULES:
        if exp >= threshold:
            level, name, base = lv, nm, threshold
    # 下一级门槛
    nxt = next((t for t, lv, nm in LEVEL_RULES if t > exp), base + 10)
    need = max(1, nxt - base)
    return level, name, exp - base, need


# ================================================================
# 404
# ================================================================
@bp.app_errorhandler(404)
def not_found(e):
    return render_template("not_found.html", title="页面未找到"), 404


# ================================================================
# API：收藏 / 进度 / 已读 / 昵称
# ================================================================
@bp.route("/api/favorite", methods=["POST"])
@login_required_api
def api_favorite():
    data = request.get_json(silent=True) or {}
    ftype = data.get("type", "")
    ref_id = str(data.get("id", ""))
    if ftype not in ("skill", "news", "course", "tutorial") or not ref_id:
        return jsonify({"ok": False, "error": "invalid"}), 400
    saved, action = repo.toggle_favorite(g.user["id"], ftype, ref_id)
    return jsonify({"ok": True, "saved": saved, "action": action})


@bp.route("/api/progress", methods=["POST"])
@login_required_api
def api_progress():
    data = request.get_json(silent=True) or {}
    course_slug = data.get("courseSlug", "")
    lesson_id = data.get("lessonId", "")
    seconds = max(0, int(data.get("seconds", 0) or 0))
    completed = bool(data.get("completed", False))
    if not course_slug or not lesson_id:
        return jsonify({"ok": False, "error": "invalid"}), 400
    course = repo.get_course(course_slug)
    lesson = repo.find_lesson(course, lesson_id) if course else None
    if not lesson:
        return jsonify({"ok": False, "error": "not_found"}), 404
    # 90% 自动完成
    if seconds >= lesson["durationSec"] * 0.9:
        completed = True
    exists = db.query(
        "SELECT 1 FROM progress WHERE user_id=%s AND course_slug=%s AND lesson_id=%s",
        (g.user["id"], course_slug, lesson_id), one=True)
    if exists:
        db.execute(
            "UPDATE progress SET seconds=%s, completed=%s, updated_at=%s WHERE user_id=%s AND course_slug=%s AND lesson_id=%s",
            (seconds, int(completed), now_str(), g.user["id"], course_slug, lesson_id))
    else:
        db.execute(
            "INSERT INTO progress (user_id,course_slug,lesson_id,seconds,completed,updated_at) VALUES (%s,%s,%s,%s,%s,%s)",
            (g.user["id"], course_slug, lesson_id, seconds, int(completed), now_str()))
    # 判断课程是否全部通关
    all_lessons = repo.all_lessons(course)
    done_ids = set(p["lessonId"] for p in repo.get_progress(g.user["id"]) if p["courseSlug"] == course_slug and p["completed"])
    course_finished = all(l["id"] in done_ids for l in all_lessons)
    return jsonify({"ok": True, "completed": completed, "courseFinished": course_finished})


@bp.route("/api/mark-complete", methods=["POST"])
@login_required_api
def api_mark_complete():
    data = request.get_json(silent=True) or {}
    course_slug = data.get("courseSlug", "")
    lesson_id = data.get("lessonId", "")
    db.execute(
        "UPDATE progress SET completed=1, seconds=GREATEST(seconds, 1), updated_at=%s WHERE user_id=%s AND course_slug=%s AND lesson_id=%s",
        (now_str(), g.user["id"], course_slug, lesson_id))
    return jsonify({"ok": True})


@bp.route("/api/read", methods=["POST"])
@login_required_api
def api_read():
    data = request.get_json(silent=True) or {}
    slug = data.get("slug", "")
    if not slug:
        return jsonify({"ok": False, "error": "invalid"}), 400
    created = repo.mark_read(g.user["id"], slug)
    return jsonify({"ok": True, "created": created})


@bp.route("/api/nickname", methods=["POST"])
@login_required_api
def api_nickname():
    data = request.get_json(silent=True) or {}
    nickname = (data.get("nickname") or "").strip()
    if not (2 <= len(nickname) <= 12):
        return jsonify({"ok": False, "error": "昵称需 2-12 字"}), 400
    db.execute("UPDATE users SET nickname = %s WHERE id = %s", (nickname, g.user["id"]))
    return jsonify({"ok": True, "nickname": nickname})


@bp.route("/api/clear-records", methods=["POST"])
@login_required_api
def api_clear_records():
    uid = g.user["id"]
    db.execute("DELETE FROM progress WHERE user_id = %s", (uid,))
    db.execute("DELETE FROM favorites WHERE user_id = %s", (uid,))
    db.execute("DELETE FROM read_records WHERE user_id = %s", (uid,))
    return jsonify({"ok": True})


# ================================================================
# 管理后台
# ================================================================
@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if is_admin():
        return redirect("/admin")
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""
        row = db.query("SELECT * FROM admins WHERE username = %s", (username,), one=True)
        if row and check_password_hash(row["password_hash"], password):
            session.permanent = True
            session["admin_id"] = row["id"]
            session["admin_name"] = username
            return jsonify({"ok": True, "redirect": "/admin"})
        return jsonify({"ok": False, "error": "账号或密码不正确"}), 400
    return render_template("admin_login.html", title="管理登录")


@bp.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    return redirect("/admin/login")


@bp.route("/admin")
def admin():
    if not is_admin():
        return redirect("/admin/login")
    tab = request.args.get("tab", "skills")
    if tab not in ("skills", "courses", "tutorials", "news"):
        tab = "skills"
    counts = {
        "skills": len(db.query("SELECT 1 FROM skills")),
        "courses": len(db.query("SELECT 1 FROM courses")),
        "tutorials": len(db.query("SELECT 1 FROM tutorials")),
        "news": len(db.query("SELECT 1 FROM news_digests")),
        "users": len(db.query("SELECT 1 FROM users")),
    }
    return render_template("admin.html", title="管理后台", tab=tab, counts=counts)


@bp.route("/admin/api/list/<kind>")
def admin_list(kind):
    if not is_admin():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    table_map = {"skills": "skills", "courses": "courses", "tutorials": "tutorials", "news": "news_digests"}
    if kind not in table_map:
        return jsonify({"ok": False}), 400
    rows = db.query(f"SELECT * FROM {table_map[kind]} ORDER BY sort_order ASC, id DESC LIMIT 200")
    return jsonify({"ok": True, "rows": rows})


@bp.route("/admin/api/save/<kind>", methods=["POST"])
def admin_save(kind):
    if not is_admin():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    table_map = {"skills": ("skills", "slug"), "courses": ("courses", "slug"),
                 "tutorials": ("tutorials", "slug"), "news": ("news_digests", "id")}
    if kind not in table_map:
        return jsonify({"ok": False}), 400
    table, pk = table_map[kind]
    key = data.pop(pk, None)
    if not key:
        return jsonify({"ok": False, "error": "缺少主键"}), 400
    allowed = ADMIN_EDITABLE[table]
    payload = {k: v for k, v in data.items() if k in allowed}
    if not payload:
        return jsonify({"ok": False, "error": "无有效字段"}), 400
    exists = db.query(f"SELECT 1 FROM {table} WHERE {pk}=%s", (key,), one=True)
    if exists:
        sets = ", ".join(f"{k}=%s" for k in payload)
        db.execute(f"UPDATE {table} SET {sets} WHERE {pk}=%s", tuple(payload.values()) + (key,))
    else:
        cols = ", ".join([pk] + list(payload.keys()))
        ph = ", ".join(["%s"] * (len(payload) + 1))
        db.execute(f"INSERT INTO {table} ({cols}) VALUES ({ph})", (key,) + tuple(payload.values()))
    return jsonify({"ok": True})


@bp.route("/admin/api/delete/<kind>", methods=["POST"])
def admin_delete(kind):
    if not is_admin():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    key = str(data.get("key", ""))
    table_map = {"skills": ("skills", "slug"), "courses": ("courses", "slug"),
                 "tutorials": ("tutorials", "slug"), "news": ("news_digests", "id")}
    if kind not in table_map or not key:
        return jsonify({"ok": False}), 400
    table, pk = table_map[kind]
    db.execute(f"DELETE FROM {table} WHERE {pk}=%s", (key,))
    return jsonify({"ok": True})


ADMIN_EDITABLE = {
    "skills": {"name", "summary", "category", "tags", "installs", "updated_at", "is_new",
               "is_updated", "has_scripts", "author", "license", "description", "features",
               "usage_steps", "notes", "agents"},
    "courses": {"title", "subtitle", "level", "tags", "total_minutes", "updated_at",
                "instructor", "description", "highlights", "prerequisites", "outline"},
    "tutorials": {"title", "summary", "category", "difficulty", "read_minutes", "updated_at",
                  "toc", "free_intro", "blocks", "related_slugs"},
    "news_digests": {"title", "summary", "date", "issue_no", "read_minutes", "tags", "items", "editor_note"},
}

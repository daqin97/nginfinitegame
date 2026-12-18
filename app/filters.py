# -*- coding: utf-8 -*-
"""Jinja2 模板过滤器与全局函数。"""
import re


def format_duration(seconds):
    """秒 -> mm:ss；>=60 分钟显示 h:mm:ss。"""
    try:
        seconds = int(seconds)
    except (ValueError, TypeError):
        return "00:00"
    if seconds >= 3600:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
    m = seconds // 60
    s = seconds % 60
    return f"{m:02d}:{s:02d}"


def format_date_cn(value):
    """2026-12-17 -> 2026 年 12 月 17 日。"""
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(value or ""))
    if not m:
        return str(value or "")
    return f"{m.group(1)} 年 {int(m.group(2))} 月 {int(m.group(3))} 日"


def inline_code(text):
    """把 `行内代码` 转成带 <code> 的 HTML（转义其余内容，安全渲染）。"""
    from markupsafe import escape, Markup
    parts = re.split(r"`([^`]+)`", str(text or ""))
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(f"<code>{escape(part)}</code>")
        else:
            out.append(str(escape(part)))
    return Markup("".join(out))


def tone_class(tone):
    """封面色 0-5 -> CSS class。"""
    return f"tone-{int(tone or 0) % 6}"


def initial(name):
    """取首字母（中文取第一个字）。"""
    return (name or "?").strip()[:1].upper()


def register_filters(app):
    app.jinja_env.filters["duration"] = format_duration
    app.jinja_env.filters["datecn"] = format_date_cn
    app.jinja_env.filters["inline_code"] = inline_code
    app.jinja_env.filters["tone_class"] = tone_class
    app.jinja_env.filters["initial"] = initial
    app.jinja_env.globals["site_name"] = "鸟哥的无限游戏"

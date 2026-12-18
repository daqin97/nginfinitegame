# 鸟哥的无限游戏

面向 AI 学习者与 Agent 使用者的「无限游戏」内容站。用 **Skill 库、JoJo News、JoJo 学院、AI 教程** 四个板块，把「装能力 → 看风向 → 学课程 → 上手练」串成一条没有终点的学习旅程；登录后解锁视频课程与教程全文，并沉淀个人学习进度。

本站为 **B/S 架构**：前端 HTML/CSS/原生 JS（Jinja2 模板渲染），后端 Python Flask，数据库 MySQL（连接失败时自动降级到 SQLite 演示库）。

---

## 一、快速开始

### 环境要求

- Python 3.9+
- MySQL 8.0+（可选；不可用时自动降级 SQLite，站点仍可运行）
- 依赖：`Flask`、`PyMySQL`、`Werkzeug`

### 安装依赖

```bash
cd /root/nginfinitegame
pip3 install Flask PyMySQL Werkzeug
```

### 一键启停脚本（推荐）

```bash
cd /root/nginfinitegame
./start.sh            # 启动独立 MySQL 实例（3307）与网站（5000）
./start.sh status     # 查看运行状态
./start.sh restart    # 重启
./start.sh stop       # 停止网站与独立 MySQL 实例
```

脚本特性：
- 自动检测端口是否已被占用，避免重复启动
- MySQL 数据目录不存在时自动初始化（`--initialize-insecure`）并创建 `birdgame` 库与用户
- 自动清理异常退出遗留的 socket / pid 锁文件；等待就绪最长 240 秒（含崩溃恢复）
- 若 MySQL 无法启动，网站仍会自动降级到 SQLite 正常运行
- 仅停止本脚本管理的独立 MySQL 实例（校验 `datadir`），不会影响系统默认的 MySQL 服务
- 日志位于 `logs/`（`flask.log`、`mysql.err` 等）

可选环境变量：`BIRD_PORT`（网站端口，默认 5000）、`BIRD_MYSQL_PORT`（MySQL 端口，默认 3307）。

### 直接运行

```bash
python3 run.py --port 5000
```

浏览器打开 `http://127.0.0.1:5000`。

其他方式：

```bash
python3 run.py --host 0.0.0.0 --port 8000   # 监听所有网卡
python3 run.py --debug                       # 调试模式
```

首次启动会自动建表并灌入演示数据（幂等，重复启动不会覆盖管理后台改过的内容）。如果看到 `[db] 使用 MySQL 数据源` 表示连上了 MySQL；如果看到 `[db] 降级使用 SQLite 数据源`，说明 MySQL 不可用，已自动切换到本地 `app/birdgame.sqlite3`，功能完全一样。

---

## 二、演示账号

### 普通用户（验证码登录）

- 任意合法邮箱均可登录；未注册邮箱会自动创建账号。
- **演示验证码固定为：`123456`**（本站不发送真实邮件）。
- 输入邮箱 → 获取验证码 → 填 `123456` → 登录/注册。

### 管理员

| 项目 | 值 |
| --- | --- |
| 地址 | `/admin/login` |
| 账号 | `admin` |
| 密码 | `123¥%&887` |

> 密码含特殊字符 `¥%&`，登录时请原样输入。管理后台可对 Skill / 日报 / 课程 / 教程做增删改，改动直接写入数据库。密码以哈希形式存储，配置文件中 `ADMIN_PASSWORD` 为明文来源，可在 `app/config.py` 修改并通过重启重置哈希。

---

## 三、数据库配置

配置集中在 `app/config.py`，也可用环境变量覆盖（便于部署到任意 MySQL）：

```bash
export BIRDGAME_DB_HOST=127.0.0.1
export BIRDGAME_DB_PORT=3307
export BIRDGAME_DB_USER=birdgame
export BIRDGAME_DB_PASSWORD=birdgame
export BIRDGAME_DB_NAME=birdgame
export BIRDGAME_SECRET_KEY="换个随机密钥"
```

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `BIRDGAME_DB_HOST` | `127.0.0.1` | MySQL 主机 |
| `BIRDGAME_DB_PORT` | `3307` | MySQL 端口 |
| `BIRDGAME_DB_USER` | `birdgame` | 数据库用户 |
| `BIRDGAME_DB_PASSWORD` | `birdgame` | 数据库密码 |
| `BIRDGAME_DB_NAME` | `birdgame` | 数据库名 |
| `BIRDGAME_SECRET_KEY` | 内置演示值 | Flask 会话签名密钥，生产务必修改 |
| `BIRDGAME_SKIP_SEED` | 空 | 设为 `1` 则启动时不灌入演示数据 |

建库 SQL（如用自备 MySQL）：

```sql
CREATE DATABASE IF NOT EXISTS birdgame
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'birdgame'@'%' IDENTIFIED BY 'birdgame';
GRANT ALL PRIVILEGES ON birdgame.* TO 'birdgame'@'%';
FLUSH PRIVILEGES;
```

表结构由代码自动创建，无需手工执行 DDL。

---

## 四、目录结构

```
nginfinitegame/
├── start.sh                    # 一键启停脚本（MySQL + 网站）
├── run.py                      # 启动入口
├── app/
│   ├── __init__.py             # 应用工厂
│   ├── config.py               # 配置：数据库、密钥、管理员、验证码、视频地址
│   ├── db.py                   # 数据库层：MySQL 优先 + SQLite 降级、建表
│   ├── repository.py           # 数据仓储：页面取数唯一入口
│   ├── routes.py               # 全部路由与 API、权限守卫
│   ├── filters.py              # Jinja2 过滤器（时长/日期/行内代码等）
│   ├── data/
│   │   ├── skills.py           # 20 条 Skill 数据 + 安装命令生成
│   │   ├── news.py             # 8 期日报 / 18 条快讯 / 6 个工具
│   │   ├── courses.py          # 6 门课程（2-3 章、4-6 课时）
│   │   ├── tutorials.py        # 8 篇教程（多类型 block）
│   │   ├── media.py            # 视频地址集中引用
│   │   └── seed.py             # 种子数据写入（幂等）
│   ├── templates/              # Jinja2 页面模板
│   │   ├── base.html           # 全局框架：导航/抽屉/页脚/登录弹层
│   │   ├── home.html  skills.html  skill_detail.html
│   │   ├── news.html  news_detail.html
│   │   ├── academy.html  course_detail.html  learn.html
│   │   ├── tutorials.html  tutorial_detail.html
│   │   ├── _tutorial_blocks.html  # 教程 block 渲染宏
│   │   ├── login.html  me.html  not_found.html
│   │   └── admin.html  admin_login.html
│   └── static/
│       ├── css/style.css       # 设计系统（明/暗双主题）+ 响应式 + JoJo 像素风动效
│       └── js/app.js           # 全局交互：主题切换/Toast/复制/收藏/登录弹层/抽屉
```

---

## 三·五、明暗主题与像素风动效

站点提供 **浅色（暖金纸上卡片，默认）** 与 **深色（夜空）** 两套主题：

- 顶部导航栏右侧的太阳/月亮图标按钮，或移动端抽屉里的「主题模式」行，点击即可切换。
- 主题偏好保存在 `localStorage` 的 `birdgame:v1:theme` 键，刷新后保持；首屏有防闪烁脚本，不会闪白/闪黑。
- 所有颜色通过 CSS 变量驱动（`app/static/css/style.css` 顶部的 `:root` / `[data-theme="dark"]` / `[data-theme="light"]`），要改配色只需调整这几个变量块。
- 切换时带 200ms 平滑过渡与一次像素闪光反馈；全局尊重 `prefers-reduced-motion`，开启减少动效后自动关闭所有动画。

**JoJo 像素风细节动效** 集中在 CSS 的「像素风细节动效」区块：`steps()` 分级跳动、像素边角描边（`.pixel-frame`）、扫描线（`.pixel-scanlines`）、打字机像素光标（eyebrow 后缀）等，均为克制的点缀，不喧宾夺主。

---

## 五、数据替换说明

所有内容来自 `app/data/` 下的 Python 数据文件，页面只通过 `app/repository.py` 取数。替换真实数据时有两种方式：

1. **改数据文件**：编辑 `skills.py` / `news.py` / `courses.py` / `tutorials.py`，重启后执行幂等更新（已存在记录按主键更新）。
2. **管理后台**：访问 `/admin/login` 登录后，在后台直接编辑各字段；改动写入数据库，重启不会被演示数据覆盖。

### 视频地址

视频地址集中配置在 `app/config.py` 的 `VIDEO_URLS` 数组，`app/data/media.py` 引用它，课程数据按课时顺序轮换分配。替换为自己的视频时，只需修改这一个数组：

```python
VIDEO_URLS = [
    "https://media.w3.org/2010/05/sintel/trailer.mp4",
    "https://media.w3.org/2010/05/bunny/trailer.mp4",
    "https://media.w3.org/2010/05/video/movie_300.mp4",
    "https://media.w3.org/2010/05/sintel/trailer.webm",
]
```

> 当前为 W3C 公开示例视频，仅用于演示播放器。若视频加载失败，播放页会显示降级面板与重试按钮，不影响进度记录。

---

## 六、功能与权限

| 能力 | 访客 | 登录用户 |
| --- | --- | --- |
| 浏览 Skill / News / 课程大纲 / 教程摘要 | ✓ | ✓ |
| 复制 Skill 安装命令 | ✓ | ✓ |
| 观看课程视频、记录进度、自动续播 | ✗ | ✓ |
| 阅读教程全文与复制代码 | ✗（登录墙，正文不写入 DOM） | ✓ |
| 收藏 / 标记已读 / 个人中心 | ✗（触发登录，登录后自动补完） | ✓ |
| 管理后台 | ✗ | 管理员 |

- 未登录访问 `/learn/*`、`/me` 会重定向到 `/login?redirect=...`，登录后精确回跳。
- `redirect` 做了站内路径白名单校验，`http://`、`//evil.com` 等外部地址会被忽略并回到首页。
- 进度规则：≥90% 自动通关并提示进入下一课；每 5 秒、暂停、切课时、离开页面保存；重新进入从上次位置续播。

---

## 七、技术说明

- 纯前端依赖仅 `lucide` 风格的**内联 SVG 图标**（无外部图片、无外部字体、无 UI 组件库）。
- 图标、封面纹样全部为内联 SVG / CSS 渐变，无外链资源。
- 后端会话用服务端 `sessions` 表 + Flask 签名 Cookie；退出登录清除会话。
- 复制按钮优先用 `navigator.clipboard`，不可用时降级到 `execCommand`。
- 尊重 `prefers-reduced-motion`，所有动效 ≤220ms。
- 全站全部简体中文，界面日期统一 2026-11 ~ 2026-12。

> 说明：站点内容为演示数据，AI 生成内容仅供参考。本演示站点不涉及任何真实计费、支付、订单、额度或真实模型调用。

# -*- coding: utf-8 -*-
"""「鸟哥的无限游戏」AI 学习型网站教程数据。

集中存放 8 篇原创教程的结构化内容，供首页卡片、详情页正文与相关推荐复用。
slug 是唯一标识，relatedSlugs 必须指向本列表中存在的其他 slug。
"""

TUTORIALS = [
    {
        "slug": "claude-code-custom-api",
        "title": "Claude Code 接入自定义接口：settings.json 从零到可用",
        "summary": "用一份可直接复制的 settings.json，把 Claude Code 指向自己的自定义接口，并学会验证连通与排查常见错误。",
        "category": "Claude Code",
        "difficulty": "入门",
        "readMinutes": 8,
        "updatedAt": "2026-12-05",
        "coverTone": 0,
        "toc": [
            "认识 settings.json 的位置",
            "配置环境变量切换到自定义接口",
            "一个完整可用的配置示例",
            "验证与排错",
        ],
        "freeIntro": [
            "很多人第一次让 Claude Code 连接自建接口服务时，会到处找「模型地址填在哪」。答案其实集中在一个文件里：settings.json。",
            "它分为用户级和项目级两层，项目级配置可以随仓库共享给团队，用户级配置则只对你自己生效。理解这个层次，是避免把密钥误提交的关键。",
            "这篇教程用一份最小可用的配置走完全流程，从写文件到发一个真实请求验证，每一步都能照着做。",
        ],
        "blocks": [
            {"type": "h2", "text": "认识 settings.json 的位置"},
            {"type": "p", "text": "Claude Code 读取两级配置：用户级在 home 目录的 .claude/settings.json，项目级在当前仓库的 .claude/settings.json。同名设置项以项目级为准，因此团队共享的端点配置适合放在项目级。"},
            {"type": "p", "text": "项目级配置会被 git 跟踪，用户级不会。这个区别决定了哪些内容能写进去：端点地址这类信息可以共享，凭据则尽量通过环境变量注入，不要写进会被提交的文件。"},
            {"type": "h2", "text": "配置环境变量切换到自定义接口"},
            {"type": "p", "text": "在配置的 env 字段里设置 ANTHROPIC_BASE_URL 指向你的接口地址，用 ANTHROPIC_AUTH_TOKEN 提供访问凭据，还可以用 ANTHROPIC_MODEL 指定默认模型名。启动 Claude Code 时这些变量会被注入到进程中。"},
            {"type": "warn", "text": "不要把真实密钥写进项目级 settings.json 并提交到仓库。更稳妥的做法是把密钥放在本地 shell 环境或密钥管理工具里，配置文件只保留引用。本文示例中的密钥是演示用的假值，请替换为你自己的凭据。"},
            {"type": "h2", "text": "一个完整可用的配置示例"},
            {"type": "p", "text": "下面是一个本项目可直接使用的 settings.json。permissions 段限制了允许与禁止的工具调用，env 段完成接口切换。把文件放到项目的 .claude/ 目录下即可生效。"},
            {"type": "code", "lang": "json", "caption": "项目级配置：.claude/settings.json", "code": """{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8000/v1",
    "ANTHROPIC_AUTH_TOKEN": "sk-local-dev-key",
    "ANTHROPIC_MODEL": "my-local-model"
  },
  "permissions": {
    "allow": ["Read", "Edit", "Bash(git status:*)"],
    "deny": ["Bash(rm -rf:*)"]
  }
}
"""},
            {"type": "h2", "text": "验证与排错"},
            {"type": "steps", "items": [
                "在服务机器上启动接口服务，并确认 /v1/messages 路径可访问。",
                "用 curl 发一个最小请求，确认鉴权头与模型名都被接受。",
                "回到项目目录启动 Claude Code，观察是否正常进入对话。",
                "若连接失败，先核对地址末尾的 /v1 是否与接口要求一致。",
            ]},
            {"type": "code", "lang": "bash", "caption": "用 curl 验证接口连通性", "code": """# 确认配置已被 Claude Code 读取
claude config list

# 发一个最小请求，验证鉴权与模型名
curl -sS http://127.0.0.1:8000/v1/messages \\
  -H "x-api-key: sk-local-dev-key" \\
  -H "anthropic-version: 2023-06-01" \\
  -H "content-type: application/json" \\
  -d '{"model":"my-local-model","max_tokens":32,"messages":[{"role":"user","content":"ping"}]}'
"""},
            {"type": "tip", "text": "如果 curl 能通但 Claude Code 报鉴权错误，通常是 token 字段名不匹配：不少兼容接口用 x-api-key，另一部分用 Authorization: Bearer，按你的接口文档调整即可。"},
            {"type": "checklist", "items": [
                "配置文件放在正确的用户级或项目级目录",
                "BASE_URL 带有接口要求的路径前缀",
                "模型名与接口实际提供的名称一致",
                "真实密钥未进入版本库",
            ]},
        ],
        "relatedSlugs": ["skill-md-guide", "mcp-client-integration", "codex-first-week"],
    },

    {
        "slug": "weekly-report-to-ppt-outline",
        "title": "用提示词把周报做成一份能汇报的 PPT 大纲",
        "summary": "不用手动排版，靠角色设定与结构化输入，把零散周报变成有结论、有图表的分页大纲。",
        "category": "提示词",
        "difficulty": "入门",
        "readMinutes": 6,
        "updatedAt": "2026-12-12",
        "coverTone": 1,
        "toc": [
            "先给模型一个清晰的角色与目标",
            "用结构化输入减少信息丢失",
            "可直接套用的提示词模板",
            "把大纲打磨成汇报稿",
        ],
        "freeIntro": [
            "把周报丢给模型说「做成 PPT」，得到的结果往往是一堆平铺的要点，没有重点，也没有分页逻辑。",
            "差别不在模型能力，而在提示词是否说清了三件事：它是谁、要产出什么、按什么规则组织。",
            "这篇教程给出一套可直接复制的模板，并以一份真实风格的周报为例，说明每一步为什么这么写。",
        ],
        "blocks": [
            {"type": "h2", "text": "先给模型一个清晰的角色与目标"},
            {"type": "p", "text": "角色决定了表达口吻。写「你是一位善于向上汇报的项目负责人」，模型会倾向于先给结论、再给依据；只说「帮我整理」，它更可能按原文顺序复述。"},
            {"type": "p", "text": "目标要具体到页数与产物形态。例如「8 页以内的 PPT 大纲，每页含标题、要点和图表建议」，比「做成 PPT」可执行得多。"},
            {"type": "h2", "text": "用结构化输入减少信息丢失"},
            {"type": "p", "text": "原始周报通常是流水账。与其让它自由发挥，不如先约定分类维度：完成了什么、带来什么结果、遇到什么问题、下周做什么。模型按槽位填充，遗漏会更少。"},
            {"type": "steps", "items": [
                "把周报原文原样粘贴，不要提前删减。",
                "在提示词里写明分类维度和每类的条目上限。",
                "要求保留原始数字，不自造指标。",
                "指定第一页为结论摘要、最后一页为计划与风险。",
            ]},
            {"type": "h2", "text": "可直接套用的提示词模板"},
            {"type": "p", "text": "下面是一份完整模板，已内置一份周报示例。使用时把「输入周报」一段替换为你的真实内容，其余规则保持不动即可。"},
            {"type": "code", "lang": "markdown", "caption": "周报转 PPT 大纲提示词模板", "code": """# 角色
你是一位善于向上汇报的项目负责人。

# 任务
把下面的周报改写成一份 8 页以内的 PPT 大纲。

# 输入周报
本周完成了登录模块重构，接口平均耗时从 420ms 降到 180ms；
回调逻辑仍有 3 个边缘用例未覆盖；下周计划补齐回调测试并上线灰度。

# 输出要求
1. 每页给出：标题（不超过 12 字）、3 个以内的要点、建议的图表类型。
2. 第一页写结论摘要，最后一页写下周计划与风险。
3. 正文页按「完成了什么 / 带来什么结果 / 遇到什么问题」组织。
4. 不虚构数字；原文没有的数据，标注为「缺少数据支撑」。
5. 用 Markdown 二级标题表示分页。
"""},
            {"type": "h2", "text": "把大纲打磨成汇报稿"},
            {"type": "p", "text": "拿到大纲后，不要急着做图。先检查结论页是否真的能独立成立：只看第一页，听众能否知道这周的核心进展？如果不能，把最有力的数字提到结论页。"},
            {"type": "tip", "text": "让模型再跑一遍「挑刺」提示：请指出这份大纲中缺乏证据支撑的要点。它常能发现你忽略的薄弱环节，比自己逐页检查更快。"},
            {"type": "checklist", "items": [
                "结论页能独立说明本周成果",
                "每个数字都能在原文找到来源",
                "风险页写的是真实问题而非泛泛而谈",
                "每页都配了合适的图表类型",
            ]},
        ],
        "relatedSlugs": ["prompt-template-library", "skill-md-guide", "repeatable-work-automation"],
    },

    {
        "slug": "skill-md-guide",
        "title": "Skill 的 SKILL.md 怎么写：从目录结构到正文组织",
        "summary": "讲清 SKILL.md 的存放位置、frontmatter 字段与渐进式披露写法，附一份完整可落地的技能文件。",
        "category": "Claude Code",
        "difficulty": "进阶",
        "readMinutes": 11,
        "updatedAt": "2026-11-28",
        "coverTone": 2,
        "toc": [
            "SKILL.md 放在哪里",
            "frontmatter 的两个关键字段",
            "正文用渐进式披露组织",
            "一份完整的 SKILL.md 示例",
            "常见误区",
        ],
        "freeIntro": [
            "Skill 的本质是一份约定好格式的说明文件：告诉助手在什么场景下被唤起，以及唤起后按什么流程做事。",
            "写好它的难点不在于写多少，而在于把「什么时候用」和「怎么用」分开表达，让模型先判断场景，再读取细节。",
            "这篇教程从目录结构讲起，给出一份完整的 SKILL.md，并指出几个新手容易踩的坑。",
        ],
        "blocks": [
            {"type": "h2", "text": "SKILL.md 放在哪里"},
            {"type": "p", "text": "项目级技能放在仓库的 .claude/skills/ 目录下，每个技能一个子目录，目录名与技能标识保持一致。入口文件固定为 SKILL.md，助手通过扫描这个路径来发现技能。"},
            {"type": "code", "lang": "bash", "caption": "创建一个名为 weekly-report 的技能目录", "code": """mkdir -p .claude/skills/weekly-report
touch .claude/skills/weekly-report/SKILL.md

# 最终结构
# .claude/skills/weekly-report/SKILL.md
"""},
            {"type": "h2", "text": "frontmatter 的两个关键字段"},
            {"type": "p", "text": "文件顶部的 YAML frontmatter 中，name 是技能标识，description 决定是否会被唤起。description 要同时写清「做什么」和「什么时候用」，后者往往比前者更重要。"},
            {"type": "tip", "text": "在 description 里列出用户常说的口语词，例如「整理周报」「写周报」，比只用抽象描述更容易命中真实提问。"},
            {"type": "h2", "text": "正文用渐进式披露组织"},
            {"type": "p", "text": "正文先写目标，再写工作流程，最后写输出格式。这样模型在需要细节时才深入阅读，避免把大段规则一次性塞进上下文。"},
            {"type": "warn", "text": "不要把长篇示例直接堆在 SKILL.md 里。需要大块参考资料时，拆成同目录下的独立文件，并在正文中说明何时去读，保持入口文件简洁。"},
            {"type": "h2", "text": "一份完整的 SKILL.md 示例"},
            {"type": "p", "text": "下面是一份可直接使用的技能文件。它定义了四段式周报的整理规则，并把「不推测数字」写成明确约束。"},
            {"type": "code", "lang": "markdown", "caption": ".claude/skills/weekly-report/SKILL.md", "code": """---
name: weekly-report
description: 把散乱的周报草稿整理成结构化的团队周报。当用户提到「整理周报」「写周报」「周报草稿」时使用本技能。
---

# 团队周报整理

## 目标
把用户提供的零散工作记录，整理成「完成 / 进行中 / 风险 / 下周计划」四段式周报。

## 工作流程
1. 读取用户给出的原始记录，逐条归类到四个段落。
2. 每条记录保留原有数字，不做推测。
3. 风险段只写记录中明确提到的问题。
4. 输出用 Markdown，每段不超过 5 条。

## 输出格式
用四个二级标题分段：完成、进行中、风险、下周计划。
每段用无序列表呈现，条目保留原始表述与数字。
"""},
            {"type": "h2", "text": "常见误区"},
            {"type": "p", "text": "最常见的三个问题是：description 只写功能不写触发场景、流程步骤含糊到无法执行、输出格式没有明确约束。逐项对照检查，通常能显著提升技能的命中率和稳定性。"},
            {"type": "checklist", "items": [
                "目录名与 frontmatter 中的 name 一致",
                "description 同时覆盖功能与触发词",
                "工作流程是可执行的编号步骤",
                "输出格式有可验证的约束",
            ]},
        ],
        "relatedSlugs": ["claude-code-custom-api", "mcp-client-integration", "prompt-template-library"],
    },

    {
        "slug": "codex-first-week",
        "title": "Codex 上手第一周：安装、配置与第一个真实任务",
        "summary": "从安装登录到配置文件，再到让助手读懂陌生仓库，给出第一周循序渐进的练习路线。",
        "category": "Codex",
        "difficulty": "入门",
        "readMinutes": 9,
        "updatedAt": "2026-12-01",
        "coverTone": 3,
        "toc": [
            "安装与首次登录",
            "认识配置文件 config.toml",
            "第一个真实任务：读懂陌生仓库",
            "让修改更安全",
            "一周练习路线",
        ],
        "freeIntro": [
            "命令行形态的编码助手上手很快，但要把「能用」变成「敢用」，需要先把权限边界和审阅习惯建立起来。",
            "这篇教程按第一周的节奏安排：先跑通安装，再理解配置，然后用一个只读任务建立信任，最后才放开修改权限。",
            "所有命令和配置都给出完整示例，跟着做一遍就能形成自己的安全基线。",
        ],
        "blocks": [
            {"type": "h2", "text": "安装与首次登录"},
            {"type": "p", "text": "通过包管理器全局安装命令行工具，然后用登录命令完成鉴权。安装后先用版本命令确认环境正常，再进入项目目录开始工作。"},
            {"type": "code", "lang": "bash", "caption": "安装、登录并确认版本", "code": """npm install -g @openai/codex
codex login
codex --version
"""},
            {"type": "h2", "text": "认识配置文件 config.toml"},
            {"type": "p", "text": "配置文件位于 home 目录的 .codex/config.toml。它决定默认模型、提供方地址、凭据环境变量名，以及执行操作前的审批策略。字段名和取值以你安装的版本文档为准。"},
            {"type": "code", "lang": "toml", "caption": "一份最小可用的 config.toml", "code": """model = "gpt-5"
model_provider = "openai"
approval_policy = "on-request"

[model_providers.openai]
name = "OpenAI"
base_url = "https://api.openai.com/v1"
env_key = "OPENAI_API_KEY"
wire_api = "responses"
"""},
            {"type": "h2", "text": "第一个真实任务：读懂陌生仓库"},
            {"type": "p", "text": "第一次使用，不要上来就让它改代码。先给一个只读任务：解释目录结构、找出入口文件、说明构建命令。这样你能观察它是否真的读对了文件。"},
            {"type": "steps", "items": [
                "进入一个你熟悉的小仓库，提出「列出主要模块及职责」。",
                "追问「程序的入口在哪，启动命令是什么」。",
                "对照自己的理解核对答案，记录偏差。",
                "确认可靠后，再让它做单文件的小修改。",
            ]},
            {"type": "tip", "text": "提问时主动限定范围，例如「只看 src/api 目录」。范围越小，答案越容易验证，也越能建立你对工具的判断力。"},
            {"type": "h2", "text": "让修改更安全"},
            {"type": "p", "text": "审批策略设置为按需确认，可以在执行写入或命令前先征求你的同意。养成每次查看改动差异的习惯，是把助手纳入日常开发的关键一步。"},
            {"type": "warn", "text": "不要把审批策略长期设为自动通过，尤其是在包含敏感文件或生产配置的目录里。自动执行会放大一次错误判断的影响范围。"},
            {"type": "h2", "text": "一周练习路线"},
            {"type": "p", "text": "七天不必每天都很重：前两天熟悉命令与配置，中间三天做只读分析，最后两天尝试小改动并完整审阅。节奏比强度更重要。"},
            {"type": "checklist", "items": [
                "安装后能用 version 命令确认环境",
                "配置文件中的审批策略符合你的预期",
                "完成过至少一次只读的仓库分析任务",
                "每次修改后都查看过差异",
            ]},
        ],
        "relatedSlugs": ["claude-code-custom-api", "gemini-cli-large-files", "repeatable-work-automation"],
    },

    {
        "slug": "gemini-cli-large-files",
        "title": "Gemini CLI 处理大文件：分块、预处理与上下文管理",
        "summary": "面对超出上下文的大日志和大文件，用分块与预处理把问题拆小，让分析稳定又省钱。",
        "category": "Gemini",
        "difficulty": "进阶",
        "readMinutes": 12,
        "updatedAt": "2026-11-20",
        "coverTone": 4,
        "toc": [
            "先搞清楚上下文从哪里来",
            "用 GEMINI.md 固化项目背景",
            "大文件的分块处理策略",
            "结合 shell 工具预处理",
            "控制成本与上下文",
        ],
        "freeIntro": [
            "把几百兆的日志直接丢给命令行助手，结果往往是上下文被截断，模型只看到文件开头。",
            "正确的思路是先缩小输入：用项目说明固定背景，用 shell 工具过滤无关内容，再按块交给模型分析。",
            "这篇教程用日志分析场景，演示一套可以迁移到其他大文件任务的通用流程。",
        ],
        "blocks": [
            {"type": "h2", "text": "先搞清楚上下文从哪里来"},
            {"type": "p", "text": "命令行助手的上下文由几部分组成：当前目录的项目说明文件、你在提示里用 @ 引用的文件内容、以及对话历史。大文件一旦被整体引用，很容易挤占其余信息的空间。"},
            {"type": "h2", "text": "用 GEMINI.md 固化项目背景"},
            {"type": "p", "text": "把稳定的背景信息写进项目根目录的 GEMINI.md，例如技术栈、日志格式、回答语言。这样每次提问不必重复交代，把上下文留给真正的数据。"},
            {"type": "code", "lang": "markdown", "caption": "项目根目录的 GEMINI.md", "code": """# 项目背景

这是一个 Python FastAPI 服务，源码在 src/ 目录。
日志格式为：时间 级别 模块 消息。

# 回答约定
- 用简体中文回答。
- 涉及数字时给出来源文件与行号。
- 不确定的地方明确说明，不要猜测。
"""},
            {"type": "h2", "text": "大文件的分块处理策略"},
            {"type": "p", "text": "当无法一次性读入时，按固定行数切分文件，再逐块分析，最后汇总。切块时保留行号信息，方便把结论定位回原始文件。"},
            {"type": "steps", "items": [
                "估算文件大小与可用上下文的比例，决定块大小。",
                "按行切分，保留可读的文件名后缀。",
                "逐块提问，要求输出结构化结论。",
                "汇总各块结果，检查跨块重复的问题。",
            ]},
            {"type": "code", "lang": "bash", "caption": "按 2000 行切分日志并逐块分析", "code": """mkdir -p chunks
split -l 2000 --numeric-suffixes=1 --additional-suffix=.log app.log chunks/part-

for f in chunks/part-*.log; do
  gemini -p "统计这个文件里的 ERROR 数量并归纳原因 @$f"
done
"""},
            {"type": "h2", "text": "结合 shell 工具预处理"},
            {"type": "p", "text": "很多问题并不需要全文。先用 grep、awk 这类工具过滤出相关行，再交给模型，输入量往往能下降一个数量级，结论也更聚焦。"},
            {"type": "code", "lang": "bash", "caption": "先抽取错误行，再交给模型归纳", "code": """# 抽取前 200 条错误及行号
grep -n "ERROR" app.log | head -n 200 > errors.txt

# 只分析过滤后的结果
gemini -p "归纳这些错误的主要类型 @errors.txt"
"""},
            {"type": "tip", "text": "预处理时把行号一起保留下来。后续要核对结论时，可以直接跳回原始文件的对应位置，省去反复搜索。"},
            {"type": "h2", "text": "控制成本与上下文"},
            {"type": "p", "text": "长对话会累积历史，导致后续请求携带大量无关内容。处理完一个大文件后，开一个新会话再处理下一个，能让上下文保持干净。"},
            {"type": "warn", "text": "不要相信被截断文件得出的「全量统计」。如果模型没有读到完整输入，它给出的总数可能只是所见部分，务必在提示词中要求它说明基于多少行得出结论。"},
            {"type": "checklist", "items": [
                "项目背景已写入 GEMINI.md",
                "大文件已按合理大小切块",
                "分析前已用过滤工具缩小输入",
                "结论能定位回原始文件行号",
            ]},
        ],
        "relatedSlugs": ["repeatable-work-automation", "codex-first-week", "prompt-template-library"],
    },

    {
        "slug": "mcp-client-integration",
        "title": "客户端接入 MCP 服务：注册、验证与安全边界",
        "summary": "用 stdio 方式把一个本地工具服务接入客户端，掌握注册配置、握手验证与权限控制的关键步骤。",
        "category": "客户端接入",
        "difficulty": "进阶",
        "readMinutes": 13,
        "updatedAt": "2026-12-09",
        "coverTone": 5,
        "toc": [
            "MCP 的两种传输方式",
            "在客户端注册一个 MCP 服务",
            "一个可运行的本地服务示例",
            "验证工具是否被正确发现",
            "权限与安全注意",
        ],
        "freeIntro": [
            "MCP 让助手能够调用外部工具。接入的门槛不高，但配置里几个路径和环境变量写错，工具就不会被发现。",
            "本文用一个列出本地笔记的服务作例子，从注册配置写到握手验证，形成一条完整的排查链路。",
            "你不需要预先准备复杂服务，跟着示例建一个最小实现就能跑通。",
        ],
        "blocks": [
            {"type": "h2", "text": "MCP 的两种传输方式"},
            {"type": "p", "text": "常见传输方式有两种：stdio 通过标准输入输出与本地进程通信，适合本机工具；HTTP 类传输通过网络访问远端服务。本地开发从 stdio 入手最直观，也最容易调试。"},
            {"type": "h2", "text": "在客户端注册一个 MCP 服务"},
            {"type": "p", "text": "在客户端配置的 mcpServers 段里给服务起一个名字，指定启动命令、参数与环境变量。路径请写绝对路径，避免客户端在不同工作目录下启动时找不到脚本。"},
            {"type": "code", "lang": "json", "caption": "客户端的 MCP 服务注册配置", "code": """{
  "mcpServers": {
    "local-notes": {
      "command": "python3",
      "args": ["/absolute/path/to/notes_server.py"],
      "env": {
        "NOTES_DIR": "/absolute/path/to/notes"
      }
    }
  }
}
"""},
            {"type": "h2", "text": "一个可运行的本地服务示例"},
            {"type": "p", "text": "下面的服务用 Python SDK 暴露一个工具：列出笔记目录里的 Markdown 文件。它从环境变量读取目录路径，与上面的注册配置相互对应。"},
            {"type": "code", "lang": "python", "caption": "notes_server.py（需先安装 mcp 包）", "code": """# pip install mcp
from mcp.server.fastmcp import FastMCP
import os

mcp = FastMCP("local-notes")
NOTES_DIR = os.environ["NOTES_DIR"]

@mcp.tool()
def list_notes() -> list[str]:
    \"\"\"列出笔记目录里的所有 Markdown 文件。\"\"\"
    return sorted(f for f in os.listdir(NOTES_DIR) if f.endswith(".md"))

if __name__ == "__main__":
    mcp.run()
"""},
            {"type": "steps", "items": [
                "安装 Python 依赖，确保导入 mcp 不报错。",
                "创建笔记目录，并在配置里写成绝对路径。",
                "把注册配置写入客户端配置并重启客户端。",
                "在对话中要求列出工具，确认 local-notes 已出现。",
            ]},
            {"type": "h2", "text": "验证工具是否被正确发现"},
            {"type": "p", "text": "如果客户端没有列出工具，先绕过客户端直接与服务握手。手动发送一个初始化请求，能返回协议信息就说明服务本身没问题，症结在注册配置。"},
            {"type": "code", "lang": "bash", "caption": "手动发送 MCP 初始化请求进行验证", "code": """printf '%s\\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"probe","version":"1.0"}}}' \\
  | NOTES_DIR=/absolute/path/to/notes python3 /absolute/path/to/notes_server.py
"""},
            {"type": "h2", "text": "权限与安全注意"},
            {"type": "p", "text": "工具一旦注册，助手就可能在你未逐条确认的情况下调用它。给服务授予的目录和权限应当最小化，只开放确实需要读写的路径。"},
            {"type": "warn", "text": "不要把整个 home 目录或包含密钥的路径暴露给本地工具。第三方服务也要先审查它声明的工具清单，再决定是否接入。"},
            {"type": "checklist", "items": [
                "启动命令与脚本路径均为绝对路径",
                "环境变量在服务与配置两侧一致",
                "手动握手能返回协议信息",
                "工具可见范围限制在必要目录",
            ]},
        ],
        "relatedSlugs": ["claude-code-custom-api", "skill-md-guide", "gemini-cli-large-files"],
    },

    {
        "slug": "repeatable-work-automation",
        "title": "把重复工作变成自动化工作流：从脚本到钩子再到定时",
        "summary": "用三次法则筛选任务，写成可复用脚本，再用钩子与定时任务触发，并设计好失败兜底。",
        "category": "工作流",
        "difficulty": "进阶",
        "readMinutes": 10,
        "updatedAt": "2026-11-15",
        "coverTone": 0,
        "toc": [
            "用「三次法则」筛出值得自动化的事",
            "把手工步骤写成可复用脚本",
            "用钩子触发自动化",
            "定时与监控",
            "失败处理与人工兜底",
        ],
        "freeIntro": [
            "不是所有重复劳动都值得自动化。频繁变化、判断成分重的任务，强行自动化反而增加维护成本。",
            "这篇教程先给筛选标准，再讲如何把稳定的步骤固化成脚本，最后用钩子和定时器让它自己运行。",
            "整套方法不依赖特定工具，任何命令行环境都能照着搭建。",
        ],
        "blocks": [
            {"type": "h2", "text": "用「三次法则」筛出值得自动化的事"},
            {"type": "p", "text": "一件事做过三次、步骤基本一致、结果可以客观检验，就值得考虑自动化。相反，每次都要重新判断的任务，更适合先写成清单而不是脚本。"},
            {"type": "p", "text": "把选中的任务写成一句话目标，例如「每天汇总昨天的接口错误」。目标越具体，后面拆步骤越容易。"},
            {"type": "h2", "text": "把手工步骤写成可复用脚本"},
            {"type": "p", "text": "脚本要能独立运行、重复运行结果稳定。用 set -euo pipefail 让错误尽早暴露，把路径和日期参数化，避免硬编码某一天。"},
            {"type": "code", "lang": "bash", "caption": "生成昨日接口错误日报的脚本", "code": """#!/usr/bin/env bash
set -euo pipefail

YESTERDAY=$(date -d yesterday +%F)
REPORT="reports/errors-${YESTERDAY}.md"
mkdir -p reports

{
  echo "# 接口错误日报 ${YESTERDAY}"
  echo
  echo "来源：logs/app-${YESTERDAY}.log"
  echo
  grep "ERROR" "logs/app-${YESTERDAY}.log" || echo "当天无 ERROR 记录"
} > "${REPORT}"

echo "已生成 ${REPORT}"
"""},
            {"type": "steps", "items": [
                "把脚本保存为 scripts/daily_error_report.sh 并赋予执行权限。",
                "手动运行一次，确认生成的文件内容正确。",
                "再次运行，确认为同一天生成相同结果。",
                "给脚本加上日志输出，便于排查定时任务问题。",
            ]},
            {"type": "h2", "text": "用钩子触发自动化"},
            {"type": "p", "text": "有些任务不需要定时，而是随某个动作发生，比如文件被写入后记录一条审计日志。这类场景用钩子配置更合适。"},
            {"type": "code", "lang": "json", "caption": "文件变更时写入审计日志的钩子配置", "code": """{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "echo \\"[$(date +%T)] 文件已变更\\" >> .codex-edit.log"
          }
        ]
      }
    ]
  }
}
"""},
            {"type": "h2", "text": "定时与监控"},
            {"type": "p", "text": "稳定的日报类任务交给系统定时器。把输出重定向到日志文件，才能在执行失败时看到具体原因。"},
            {"type": "code", "lang": "bash", "caption": "用 crontab 每天定时执行", "code": """# 用 crontab -e 添加下面这一行
30 9 * * * /bin/bash /absolute/path/to/scripts/daily_error_report.sh >> /absolute/path/to/logs/cron.log 2>&1
"""},
            {"type": "h2", "text": "失败处理与人工兜底"},
            {"type": "p", "text": "自动化不等于无人值守。给关键任务设置结果检查：输出文件是否生成、条数是否异常、日志里是否出现报错。发现异常时退回人工处理，而不是让错误结果静默传播。"},
            {"type": "warn", "text": "不要只依赖定时器的退出状态判断成功。脚本内部吞掉错误后仍可能返回零，务必检查产出物本身是否符合预期。"},
            {"type": "checklist", "items": [
                "任务符合三次法则且目标明确",
                "脚本可重复运行且结果稳定",
                "定时或钩子触发条件已验证",
                "失败时有可见日志与人工兜底",
            ]},
        ],
        "relatedSlugs": ["gemini-cli-large-files", "codex-first-week", "skill-md-guide"],
    },

    {
        "slug": "prompt-template-library",
        "title": "提示词模板库的组织方式：命名、变量与版本",
        "summary": "把零散提示词整理成可复用模板库，用命名约定、变量占位和版本号让团队稳定复用与迭代。",
        "category": "提示词",
        "difficulty": "进阶",
        "readMinutes": 9,
        "updatedAt": "2026-12-16",
        "coverTone": 1,
        "toc": [
            "为什么需要模板库",
            "目录与命名约定",
            "用一个模板文件讲清结构",
            "变量与版本管理",
            "定期评测与淘汰",
        ],
        "freeIntro": [
            "提示词散落在聊天记录里，过两周就没人记得哪版最好。模板库要解决的是复用与迭代，而不是单纯存放文本。",
            "一套轻量的约定就够用：按场景分目录、文件名带版本、正文里把可变部分显式声明为变量。",
            "这篇教程给出一套可以直接建立起来的目录结构，并说明如何让模板随使用反馈持续变好。",
        ],
        "blocks": [
            {"type": "h2", "text": "为什么需要模板库"},
            {"type": "p", "text": "模板库带来三个直接好处：新人能复用经过验证的写法、同一任务的输出更稳定、改进有版本可追溯。它本质上是一份团队共享的操作手册。"},
            {"type": "h2", "text": "目录与命名约定"},
            {"type": "p", "text": "按场景建立一级目录，例如代码评审、写作、分析。文件名采用「标识.版本.md」的形式，一眼看出用途与迭代次数。"},
            {"type": "code", "lang": "bash", "caption": "建立模板库目录结构", "code": """mkdir -p prompts/{code-review,writing,analysis}

# 约定的目录结构
# prompts/
# ├── code-review/
# │   └── pr-review.v2.md
# ├── writing/
# │   └── weekly-report.v1.md
# └── analysis/
#     └── root-cause.v1.md
"""},
            {"type": "h2", "text": "用一个模板文件讲清结构"},
            {"type": "p", "text": "每个模板由元信息与正文组成。元信息记录标识、版本、维护者和变量清单；正文按目标、输入、输出要求组织。下面的示例可直接作为新模板的起点。"},
            {"type": "code", "lang": "markdown", "caption": "prompts/code-review/pr-review.v2.md", "code": """---
id: pr-review
version: 2
owner: frontend-team
variables: [diff, focus]
---

# 代码评审助手

## 目标
对提供的代码改动做评审，重点关注：{focus}。

## 输入
{diff}

## 输出要求
1. 先给出总体结论：通过，或需要修改。
2. 按严重程度列出问题，每条标明文件与行号。
3. 只指出真实存在的问题；没有问题时明确说明未发现明显问题。
4. 用简体中文回答。
"""},
            {"type": "steps", "items": [
                "复制一个现有模板，改掉 id 与 version。",
                "在 variables 中声明所有可变字段。",
                "把输出要求写成可逐条核对的规则。",
                "用一组真实输入试跑，确认输出符合预期。",
            ]},
            {"type": "h2", "text": "变量与版本管理"},
            {"type": "p", "text": "把会变化的内容放进变量，而不是每次改正文。这样调整模型或补充规则时，不必担心破坏已经验证过的输入结构。版本号的递增应对应一次明确的改动说明。"},
            {"type": "tip", "text": "在模板末尾追加一段简短的变更记录，写清每个版本改了什么、为什么改。半年后回看，这段记录比模板本身更能说明设计意图。"},
            {"type": "h2", "text": "定期评测与淘汰"},
            {"type": "p", "text": "准备一组固定的样例输入，每次模板改版后重跑并对比输出。长期没人使用、或评测持续变差的模板应当归档，避免库里堆积互相冲突的写法。"},
            {"type": "warn", "text": "不要在未经评测的情况下批量替换团队正在使用的模板。看似更简洁的改写，可能悄悄丢失了关键约束，导致输出质量波动。"},
            {"type": "checklist", "items": [
                "目录按场景划分，命名含版本号",
                "元信息声明了全部变量",
                "输出要求可逐条核对",
                "有固定样例用于改版评测",
            ]},
        ],
        "relatedSlugs": ["weekly-report-to-ppt-outline", "skill-md-guide", "repeatable-work-automation"],
    },
]

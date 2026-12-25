---
name: ai-daily-merged
description: AI 日报三源融合。把「何夕2077 AI资讯日报」「AIHOT 精选」「follow-builders（X/播客/博客）」三个来源交叉去重，汇总成一份中文 AI 日报。当用户要 AI 日报、AI 早报、每日 AI 新闻、AI 行业动态汇总，或需要 /ai、/日报 时使用。
---

# AI 日报三源融合（ai-daily-merged）

把三个中文/英文 AI 信息源合并成一份确定性的中文日报：

| 源 | 取数方式 | 内容 |
|---|---|---|
| **何夕2077** | `https://hex2077.dev/zh-CN/docs/YYYY-MM/YYYY-MM-DD/` | 当日 AI 资讯日报（产品更新 / 前沿研究 / 行业影响 / 开源项目 / 社媒分享） |
| **AIHOT** | `https://aihot.news/feed.xml`（精选 RSS） | 带分类的精选条目（模型发布 / 产品 / 行业动态 / 论文 / 观点） |
| **follow-builders** | `follow-builders-lite` 上游 feed | 顶级 AI builder 的 X 推文、播客、官方博客 |

设计原则：**确定性抓取 + 兜底**。任何单源失败都不影响出报；hex2077 当日未发布时自动回溯到最近可用日期。

## 依赖

- Python 3.9+，**仅标准库**（抓取与封面生成都不需要 pip 安装任何包；封面渲染中文时会尝试调用带 Pillow 的解释器，缺失则自动退化）
- 第三源取数脚本内置于 `scripts/prepare_follow_builders.py`（三级通道兜底），克隆即用；如需替换可用环境变量 `AI_DAILY_LITE_SCRIPT` 指定路径。缺失时用 `--no-follow-builders` 跳过

## 快速开始

```bash
python scripts/prepare_merged_digest.py --out digest.json
```

参数：

- `--date YYYY-MM-DD`：目标日期（GMT+8），默认今天
- `--window-hours N`：AIHOT 条目时间窗（默认 28）
- `--hex-lookback-days N`：hex2077 日报回溯天数（默认 3）
- `--no-follow-builders`：跳过第三源（离线/快速模式）
- `--out PATH`：写 JSON 文件；不传则输出到 stdout

脚本不依赖任何 API key。返回码 0 表示成功（`status` 可能为 `partial`，表示有单源失败，看 `errors` 字段）。

## 工作流

1. 运行上面的脚本，把 JSON 写入工作目录（如 `digest.json`）。
2. 读取该 JSON。
3. 按下面的「日报格式」把三源内容重新组织成一份中文日报。
4. 写入目标文件，并向用户汇报要点。

### 输出位置（建议约定）

- **主产物**：`<你的库目录>/AI日报/<YYYY-MM-DD>.md`（例如 Obsidian 库），
  文件开头必须带 frontmatter：

  ```markdown
  ---
  date: YYYY-MM-DD
  tags: [AI, 日报, 三源融合]
  ---
  ```

- **备份**：工作区 `AI日报_<YYYY-MM-DD>.md`（同名覆盖更新）。
- 目录不存在时先创建；同名文件存在则覆盖更新。

**只允许使用 JSON 内的内容**，不得凭记忆编造，不得访问 JSON 里以外的链接。

## 日报格式

```markdown
# AI日报 · YYYY年M月D日

> 来源：何夕2077（{日期}）· AIHOT（N 条）· follow-builders（M 位 builder / P 条推文）

## 🔥 今日要点
（3-5 条一句话摘要，附链接）

## 1. …（主条目，每条含「事件内容」+「值得关注的原因」）
（3-5 条最重要的，覆盖 AI Coding / 具身智能 / 端侧 AI 及其他重大事件）

## 今日速览
（低优先级但值得知道的条目，一行一条）

## Builder 观点（follow-builders）
（按 builder 分块，头衔用其 bio，要点 + 原文链接）

## 播客 / 博客
（仅当有内容；无则省略）

---
*日报整理时间：… · 来源：…*
```

## 去重与合并规则

- **同一事件多源出现 → 合并为一条**，在条目末尾注明来源（如 `（何夕2077 / AIHOT）`）。
- 主条目优先选：重大模型/产品发布、行业结构性事件、有量化数据的实证、头部公司安全事件。
- 速览收低优先级但有价值的信息，**不要因为排不进去就丢掉**。
- 侧重 **AI Coding / 具身智能 / 端侧 AI**，但不遗漏重大行业事件（融资、IPO、监管、安全）。
- 不确定的信息（单一来源、爆料）必须明确标注"待确认/单信源"。
- 空板块整段省略，不要写"暂无"占位行。

## 来源与免责声明（必带板块）

日报是**信息聚合**，不是原创报道。每期**必须**以「来源说明与免责」收尾（Markdown 与公众号版都要有），
内容如下（可直接复用，按当日实际数字替换）：

```markdown
## 来源说明与免责

本期内容不是原创报道，而是对公开信息的翻译、摘编与交叉比对，所有事实与观点均来自下列来源。

- 何夕2077 AI 资讯日报（hex2077.dev），本期取其 YYYY 年 M 月 D 日刊
- AIHOT 精选（aihot.news），本期命中 N 条
- follow-builders 上游公开 feed，本期命中 N 位 builder、N 条推文、N 期播客

另有个别条目引自公开媒体报道（如 Axios、路透社、《卫报》等），已在正文中标注。

**版权与侵权提示**：本文所有内容的著作权归原作者与原始媒体所有。本刊仅作个人学习与研究用途的
信息聚合，不用于商业用途，不对原文进行实质性修改。文中链接指向原始来源，建议读者以原文为准。
如权利人认为本刊的摘编超出合理使用范围，请联系删除，我们将第一时间处理并在后续刊物中停止使用相关内容。

**信息准确性提示**：本刊部分内容来自单一来源或媒体爆料，尚未获得官方确认，已在正文中标注
「待确认」或标注来源。请勿将本刊作为投资、法律或其他决策的唯一依据。
```

**合规要点**：① 每条尽量保留原文链接；② 单一来源/爆料必须标注；③ 不商用、不作实质性修改；
④ 明示侵权联系删除渠道。

## 微信公众号版输出（可选）

> **🔴 2026-11-13 起链接格式（阮一峰周刊式，现行标准）**：公众号版由
> `scripts/wechat_sanitize.py` 生成（脱敏 + 链接转换）。转换规则：正文
> `[text](url)` → `text[n]`（上标序号），全部 URL 按出现顺序全局去重编号，
> 收拢到文末 `## References` 章节（`- [1] 标签: URL`）；标签优先取链接文字
> 在中文标点（：，、）处的语义边界截断，避免英文单词切半。
> `build_article.py` 把 References 解析成最后一个 chapter（统计行显示
> 「References N」，兼容旧「原文链接」标题）。Obsidian 版保留 markdown
> 可点击链接不动。建稿校验口径：`inline_urls=0`、`ref_links>0`、
> chapters 统计行含「References N」。

需要转成公众号格式时，除 Markdown 日报外再产出一份可直接粘贴的 HTML：
`<工作区>/AI日报_<YYYY-MM-DD>_公众号版.html`

**公众号编辑器的硬约束**（违反会被静默剥掉样式，必须逐条自检）：

| 禁止 | 原因 |
|---|---|
| `class` / `id` 属性 | 编辑器剥离，样式全丢 |
| `<style>` / `<link>` / `<script>` | 直接被过滤 |
| `position` / `float` / `display:flex` | 不支持，布局崩坏 |
| `<div>` | 用 `<section>` 替代（公众号内部就是 section 结构） |
| 裸 `&` | 必须写 `&amp;`，否则标签解析错乱 |

**允许且推荐**：`section` + 全内联 `style`、`<strong>`、`border-radius`、`display:inline-block`、
`padding` / `margin` / `border-left` / `background`。

**版式约定**（已验证可用的一套）：
- 主色 `#165DFF`，正文 `#3D3D3D`，次要 `#8A8A8A`，浅底 `#F3F6FF`，引述底 `#FAFBFC`。
- 正文 15px / `line-height:1.85` / `letter-spacing:.4px` / `word-break:break-word`。
- 标题区用 `border-bottom:2px solid #165DFF`；主条目标题用 `border-left:4px solid #165DFF` + 字号 18px。
- 「今日要点」用浅蓝卡片，序号用 `display:inline-block` 的圆形数字徽标（不要用 `<ol>`，样式不可控）。
- 「为什么值得关注」用左侧灰蓝竖线引述块，不用 `<blockquote>`。
- **外链处理**：公众号正文里非认证账号的外链不可点击，因此原链接保留为 12px 灰色纯文本行（`word-break:break-all`），不要包 `<a>`。

**校验要点**（生成后必须跑）：正则统计 `class=`、`<style`、`<link`、`<script`、`position:`、`float:`、
`display:flex`、`<div`、裸 `&` 是否全为 0；`<section>` 与 `<strong>` 开闭数量是否相等；
与源 Markdown 的链接条数是否一致。

**使用方式**：把 HTML 在浏览器打开 → 全选复制 → 粘贴进公众号编辑器，内联样式会保留。

## 无版权封面图生成（make_cover.py）

每天产出日报的同时生成公众号封面（900×383，2.35:1，远小于 2MB 限制）：

```bash
python scripts/make_cover.py \
  --date YYYY-MM-DD --out "<库目录>/AI日报/YYYY-MM-DD_封面.png"
```

参数：`--date`（默认今天）· `--title`（默认「AI日报」）· `--subtitle`（默认「三源融合 · AI Coding / 具身智能 / 智能体安全」）· `--accent`（默认 `#165DFF`）· `--template`（可选，模板底图模式）· `--out`（必填）。

**模板模式**（推荐用于固定品牌视觉）：

```bash
python scripts/make_cover.py --date YYYY-MM-DD \
    --template "<你的品牌底图>.jpg" \
    --out "<库目录>/AI日报/YYYY-MM-DD_封面.png"
```

- 底图建议自备一张品牌模板（如 3000×1277），脚本自动等比缩放裁剪到 900×383，左下角叠加**每日日期条**（「9月30日 · 星期三」，accent 色圆角条）+ 注脚「三源融合 · 公开信息聚合」。
- 模板必须**不含具体日期**（含日期的底图只能当天用），也不要用未经授权的第三方素材。
- 若底图含 AI 生成角标，**必须保留**，不得裁剪或抹除——符合 AI 生成内容标识规定，发布平台合规。
- 模板模式需要 PIL（JPG 解码）；PIL 不可用或模板缺失时自动回落程序化模式，不阻塞出报。

**程序化模式（默认，零素材）**：纯几何绘制（渐变底 + 光斑 + 代码流装饰线 + 点阵），
零第三方素材，**无版权风险**；文字用系统自带中文字体渲染（仅屏幕渲染，字体不随文件分发）。

**解释器自举**：脚本若检测到当前解释器没有 Pillow，会自动找到带 PIL 的解释器重跑自己
（可用环境变量 `AI_DAILY_PYTHON` 指定）。输出末尾的标注可判断渲染路径：

- `(template + date chip)` → 模板模式（预期路径）
- `(text via PIL)` → 程序化模式，中文正常渲染
- `(text via builtin bitmap)` → 退化为 5x7 点阵，只有拉丁字符（无中文），可接受但需注明

失败则跳过封面继续后续流程（`cover_img` 留空），不要中断出报。

## 建稿参数自动生成（build_article.py）

发布到公众号前，需要把 Markdown 日报转成发布服务的「章节」结构。手写这份 JSON 既容易出错又耗时，
`build_article.py` 把这一步固化：

```bash
python scripts/build_article.py \
  --md "<库目录>/AI日报/YYYY-MM-DD.md" \
  --focus "焦点短语" --abstract "摘要" --cover "<封面公网直链>" \
  --out "article_YYYY-MM-DD.json" \
  --pending "待建稿_YYYY-MM-DD.json"
```

- 按固定版式解析 MD → `chapters`（今日要点 ordered list / 主条目 / 今日速览 unordered list / Builder 观点按人分块 / 播客 / 免责声明）。
- `[text](url)` 自动转成 `text url` 明文（公众号不渲染 markdown），`**加粗**` 自动剥离。
- **自动校验 `title ≤ 30`、`abstract ≤ 100`**，超限直接报错退出（退出码 2）且**不写文件**，不会静默截断——此时缩短 `--focus` / `--abstract` 重跑即可。
- `--focus` 缺省取第一条主条目标题的前 18 字；`--abstract` 缺省取前 3 条要点拼接。
- `--pending` 写出待建稿状态文件（`status=pending`），建稿成功后应改写为 `done` 并记入返回的 id，**用于防同日重复建稿**（多数发布服务没有删除草稿的接口，重跑会让草稿箱多一份）。
- 解析依赖固定版式：`## 今日要点` / 主条目 / `## 今日速览` / `## Builder 观点` / `## 播客` / `## 来源与免责声明`。改版式要同步改脚本。
- **主条目的标题层级是关键（踩过坑）**：必须写成 `## 一、xxx` / `## 二、xxx`（中文序号二级标题），**不要**写成「`## 主条目` + `### 1. xxx`」三层结构——脚本只认前者的二级标题，三层结构会把第 2 条起的内容降级成段落文字塞进第一章（统计只显示「主条目 1」）。旧三层版式仍兼容（已做 A/B 双解析），但新写的日报请用二级标题。
- **建稿前必看统计行**：脚本会打印 `chapters: N 块 | 要点 a / 主条目 b / 速览 c / Builder d / 播客 e / 免责 f`，其中 `b` 必须与 MD 里主条目条数一致（Builder 同理），不一致先改 MD 再重跑。

## 推送到微信公众号（可选，需自备发布服务）

> 本节描述的是与第三方排版/发布服务（示例为「言序」）对接的可选能力。
> 它**不是本技能的必需部分**：不推送时直接交付 Markdown 或公众号版 HTML 即可。
> 使用前需要自行开通对应服务并完成公众号绑定（公众号 API 一般仅认证号可用）。

流程概览（5 步）：

| 步骤 | 能力 | 说明 |
|---|---|---|
| 1 | 查询已绑定账号 | 查已绑定公众号与默认主题。**返回空 = 未绑定，到此为止** |
| 2 | 查询主题样式 | 可用主题（如 neon/terminal/blackgold/magma/cobalt/violet） |
| 3 | 取图片上传通道 | 一次性上传通道，上传封面拿公网直链 |
| 4 | 建稿 | 建稿（可带 `cover_img`），返回 `info_id`，**必须保存** |
| 5 | 推送草稿箱 | 用 `info_id` 推到**公众号草稿箱**（不群发） |

**硬约束（踩过坑）**：

- `title` **≤ 30 字**、`abstract` **≤ 100 字**，超一个字都被拒不给出具体长度。**建稿前先用脚本数一遍字数**。
- 标题建议固定格式：`AI日报 M.D丨焦点短语`——「AI日报 + 月.日」固定打头做栏目识别，「丨」后接当日焦点短语（≤18 字），如「AI日报 9.30丨OpenAI DevDay大爆发」。封面保持固定模板（底图 + 每日日期条 + 注脚），仅日期变。
- payload 是**扁平结构**：`title` / `abstract` / `intro` / `chapters` 同级，**不要套 `content` 包裹**。
- 块类型只有 `paragraph` / `image` / `list` / `table`；章节**不支持嵌套**。正文写**纯文本**，不要把 HTML 塞进 `content`。
- 封面走图片上传通道拿到直链（封面 ≤2MB、正文图 ≤1MB）。
- 账号默认主题为空时，推送草稿箱**必须显式传主题 id**（如 neon）。

**流程纪律**：建稿与推进草稿箱是两步——建稿只存**平台稿件库**（公众号后台看不到）；
推送草稿箱才是「**发布到公众号草稿箱**」（不群发）。
**群发红线**：真正的"群发给粉丝"永远由人工在微信公众号后台点击，任何自动化不得触碰。

**未绑定公众号的处置**：查询返回空 → 不要反复重试、也不要猜账号。
如实告知用户需要先绑定公众号，并说明公众号 API 的资质门槛（一般仅认证号可用）。
此时交付 HTML 供人工粘贴发布。

### 无头环境下绕开宿主连接器：独立 OAuth 直连（方案 A）

上面的 5 步依赖宿主把 MCP 工具注册进会话。无头自动化会话里这一步经常不成立（见「发布服务的
MCP 工具搜不到」一节），此时改用仓库内的三个脚本直连，**与宿主连接器完全解耦**：

```bash
# 一次性授权（动态客户端注册 + PKCE）
python scripts/yanxu_auth.py --manual      # 打印授权链接
python scripts/yanxu_auth.py --exchange "<回调URL或裸code>"

# 每天一条命令：刷新 token → 上传封面取直链 → build_article.py → create_article → publish_article
export YANXU_ACCOUNT_ID="<公众号ID>"        # 仓库不预置任何账号
python scripts/yanxu_publish.py --md "<日报MD>" --cover "<封面PNG>" \
  --focus "<≤18字>" --abstract "<≤100字>" --theme-id neon \
  --out "article_YYYY-MM-DD.json" --pending "待建稿_YYYY-MM-DD.json"
```

- 退出码 0 = 已进草稿箱；stdout 打印 `info_id` / `publish_id` / `media_id`，汇报时带上。
- `--dry-run` 只上传封面 + 生成 chapters，不建稿不发布（首次自检用）。
- **幂等**：`--pending` 文件 `status=done` 时自动跳过；同日重跑会让草稿箱多一份（多数服务无删除接口），非必要不重跑。
- token 存 `~/.yanxu/`（`YANXU_HOME` 可改），授权客户端有效期一般为 30 天，到期重新授权一次；日常 refresh_token 自动续期。

### 兜底：curl 直连宿主注入的 MCP 配置（方案 B，2026-12-05 新增）

某些 AI Agent 平台会在环境变量 `CODEBUDDY_MCP_CONFIG` 里注入可用的 MCP server 配置
（`mcpServers.<server>.url` + `headers`，平台托管凭据）。若会话内工具未注册，可先用
`scripts/mcp_direct_publish.py` 以 curl 走 streamable-http 直接建稿；凭据仅在内存中
使用、不落盘，也不依赖本机 OAuth token 刷新端点：

```bash
python scripts/mcp_direct_publish.py --probe   # 握手 + 列账号/主题，不建稿
python scripts/mcp_direct_publish.py --article article_YYYY-MM-DD.json \
  --cover <封面PNG> --account-id <你的公众号ID> --theme-id neon \
  --pending 待建稿_YYYY-MM-DD.json --archive article_YYYY-MM-DD.json
```

- 脚本完成 `initialize → notifications/initialized → get_upload_channel → create_article → publish_article`，
  封面必须上传成公网直链（`https://…/static/cover/…`）才会建稿；`intro` 从 article JSON 原样带出。
- **幂等**：`--pending` 的 `status=done` 直接跳过（多数服务无草稿删除接口，严禁同日重建）；成功后自动回填
  id 与 cover_url 并写 `--archive` 留档。
- 退出码 `3` 且提示 `CODEBUDDY_MCP_CONFIG` = 无平台凭据 → 此时才降级写 pending JSON 等人工补跑。
- 只推**草稿箱**，脚本内没有任何群发能力；群发永远由用户在公众号后台人工点击。
- `--server` 可指定配置里的 server key（默认 `yanxu`），`--cover-url` 可复用已上传直链。

## 每日人工审核流程（推荐）

1. 自动化产出：Markdown 日报 + 封面 PNG（写入库目录 + 工作区备份）+ 建稿 + **推送公众号草稿箱**。
2. **建稿允许自动化直接做**；建稿结果（`info_id`）汇报给用户。
3. **建稿成功后紧接着推送到公众号草稿箱**（账号 id + 显式主题 id）。语义提醒：这一步**只是进草稿箱、不是群发**——`status=1` + `media_id` 即成功。
4. **切勿调用任何"群发/发送给粉丝"类能力**；群发永远由人工在公众号后台点击。
5. 外部服务不可用时按降级策略处理：**只判定一次，不可用就立即降级**（实测 sleep 递归重试无效，只会空耗时间窗）。写待建稿状态文件后跳过该环节，在汇报中注明"服务不可用，恢复后可补跑"（日报与封面已就绪）；不要因某个环节失败中断出报。

## 定时运行

配合系统定时任务（cron / Windows 任务计划）或 AI Agent 平台的自动化能力，每天固定时间执行一次即可。
时间建议选在三个源更新之后（如工作日早上 8:00）。

## 故障速查

### hex2077 连续 404

先判定是网络抖动还是上游停更——探测目录页里的最新日期链接：

```bash
curl -s --max-time 25 "https://hex2077.dev/zh-CN/docs/" | \
  grep -oE '/docs/[0-9]{4}-[0-9]{2}/[0-9]{4}-[0-9]{2}-[0-9]{2}/' | sort -u | tail -5
```

- 目录页最新日期 ≥ 目标日期 → 抖动，重跑脚本即可。
- 目录页最新日期 < 目标日期 → **上游停更**，回溯无解。按降级策略出报，并在正文开头与「来源说明与免责」里
  如实标注该源缺位，不要假装正常。

### follow-builders 返回 0 条

lite 脚本（`follow-builders-lite`）已内置三级通道兜底：官方 raw → gh.idayer.com 镜像 → **GitHub Contents API**。判定与处置：

- **digest 输出结构（2026-12-25 修正）**：`sources.followBuilders` 里 builder 数组在 `x` 键下（lite 原始键名），本脚本已补 `builders` 别名（与 `x` 同内容）与扁平化 `tweets` 列表（每条带 `builder`/`handle` 归属字段）。消费方按直觉读 `builders` / `tweets` 键即可命中，不要再逐层下钻 `x[i].tweets`。
- 官方 `raw.githubusercontent.com` 在部分沙箱代理下连接重置（`WinError 10054`），属常态，无需处理。
- 镜像 `gh.idayer.com` 若返回 Cloudflare **error 1027 / HTTP 429**，是防火墙规则拦截当前出口 IP，**重试与等待均无效**（2026-11-20/21 连续证实）。
- 兜底 `https://api.github.com/repos/zarazhangrui/follow-builders/contents` 通常在沙箱白名单内，用 `Accept: application/vnd.github.raw+json` 取文件原文；未认证配额 60 次/小时，每期仅用 3 次。
- 上游健康度探测：`curl -s "https://api.github.com/repos/zarazhangrui/follow-builders/commits?per_page=3"`，每天约 06:30Z 有一条 `chore: update feeds`。当日 06:30Z 之前取到的是上一期，属正常。
- 仅当三级通道全挂时才按旧规则探活 + 带 `FOLLOW_BUILDERS_RAW_BASE` 重跑一次；仍 0 就省略 Builder/播客板块并在汇报注明，不阻塞出报。

### AIHOT 返回 406 / 0 条

`https://aihot.news/feed.xml` 只接受压缩传输，请求不带 `Accept-Encoding` 会返回
`406 Compression required`，表现为该源静默丢失（`status=partial`、`errors` 里有 406）。
脚本 `http_get()` 已对 AIHOT 请求加 `Accept-Encoding: gzip` 并自动 `gzip.decompress`，
正常出报无需额外操作。若自行改用其他 HTTP 客户端调用，记得同样带压缩头。

诊断：不带压缩头 `curl https://aihot.news/feed.xml` 得到 406 + `compression-required` 提示体；
带 `--compressed` 则 200 拿到 50 条。

### AIHOT 条目太少

默认 `--window-hours 28` 有时只捞到几条。内容偏少时放宽到 48 小时补抓（只取 aihot 部分，与首轮合并去重）：

```bash
python scripts/prepare_merged_digest.py --window-hours 48 --no-follow-builders --out digest48.json
```

跨窗口合并时按 URL 去重。

### 发布服务的 MCP 工具搜不到（通用经验）

无头自动化会话里，发布服务的 MCP 工具常常"不存在"（不是报错，是检索不到）。典型根因是**连接在宿主网络
未就绪时失败后就不再重连**（日志里表现为 `connection-failed` / `AbortError`），而插件本身是启用且未降级的。

- **判定一次即可**。检索不到时 **`sleep` 递归重试无效**（多次实测均落空，还会白白耗掉 token 有效期）——
  直接降级、写待建稿状态文件，等人工在客户端里触发一次交互后补跑。
- 别再用「定时预热」「模拟按键注入」这类绕路方案：脚本自报成功不等于真的建立了连接，必须以宿主日志验收。

## 安全边界

- 只读公开 HTTP 源与上游公开 feed，不要求任何凭据。
- 不修改上游仓库，不配置推送投递。
- 抓取失败时如实报告 `errors`，不要用记忆补内容。
- 本项目不含任何个人数据（账号、密钥、私有路径）。

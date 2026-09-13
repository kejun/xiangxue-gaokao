# “更新数据”完整执行工作流

适用仓库：`kejun/xiangxue-gaokao`。入口：根目录 `AGENTS.md`；机器可读阶段定义：`.agents/workflows/update-data.yaml`。执行者是有网络、文件、命令与仓库访问能力的 Agent。YAML 是执行规范，**不是已安装的自主爬虫引擎**。

下次在读取此仓库的 Agent 中说：**“更新数据，按仓库工作流执行。”** Agent 应从第 1 步一直推进到更新报告；如果只是打开普通聊天而没有仓库访问能力，需要先提供仓库。无需再次描述来源与操作细节。

## 0. 完成标准与边界

成功更新必须同时满足：官方版本发现完成、原始文件可追溯、分页总量完整、候选数据差异已解释、自动校验和界面验证通过、GitHub 提交已推送；若当前授权含部署，还需验证 Vercel 上线。缺少任何一项均不可报告“全部更新完成”。

不承诺每次把未知值变成已知值。官方未发布、源站不可访问、源数据本身不完整，都可能阻止某类更新。用 `updated`、`no_change`、`partial`、`blocked` 区分结果。来源访问失败时不能给出 `no_change`。可独立发布的部分更新可以保留其他已验证旧数据，但必须注明各自年份，不能混合年度字段造成误导。

本工作流不自动执行定时任务，不自动开通付费服务，不把 Token 放到文件里。发布行为遵循当前用户授权；没有权限时先完成可审查候选、报告和本地提交，再告知具体阻塞。

## 1. 准备独立更新环境

执行前检查 `git status --short`、远程地址与默认分支；远程应指向本项目。`git fetch origin` 后检查分支差异。不得重置用户修改，不覆盖远程提交。准备独立 worktree，例如：

```bash
# 在仓库根目录执行；若该运行 ID 已存在，请换新的时间戳。
RUN_ID=$(date -u +%Y%m%dT%H%M%SZ)
git worktree add -b "data/update-$RUN_ID" "../xiangxue-data-$RUN_ID" origin/main
cd "../xiangxue-data-$RUN_ID"
mkdir -p ".data-update/$RUN_ID/raw" "docs/data-updates/$RUN_ID"
cp public/data/core.json ".data-update/$RUN_ID/baseline-core.json"
cp public/data/data-manifest.json ".data-update/$RUN_ID/baseline-manifest.json"
npm ci
python scripts/data-update-report.py --out ".data-update/$RUN_ID/baseline-inventory.json"
```

Node.js 22+；Python 3；PDF 解析需要 Poppler `pdftotext`。`.data-update/` 是临时原始文件与基线区，已加入忽略规则。原始文件应保存在有保留期的工件存储，或者保存必要的无敏感、可再分发事实快照到 `data/reference/`；不要只依赖临时目录。报告写明归档位置与校验和。不得提交个人档案、浏览器登录状态、Cookie 或凭据。

## 2. 发现最新官方数据，按类别确定年份

先读 `docs/DATA_OVERVIEW.md` 和 manifest.sources，再访问考试院官方栏目与查询入口。搜索用于发现公告，最终以打开的官方正文、附件和查询结果为证据。不要猜测下一年度 URL、接口数字或隐藏表单字段。

每次必须检查：投档线、一分一段、招生计划、学校名录、双一流调整、985/211 更名映射、目标届政策与招生章程、既有缺口的相关学校官方页面。重大官方更正即使年份没变也算新数据。

- **历史窗口**：最近三个已取得完整普通批投档线及一分一段的年度。新年只有计划、没有投档线时，不能滚动历史窗口。
- **当年计划**：单独核定年度。当前模型的计划没有独立年份；跨年度计划先归档候选，完成数据模型与页面年度标识适配前，不覆盖旧年度计划。
- **未来考生届别**：保持产品目前 2027 届定位，除非用户要求迁移；最新历史年份不等于考生届别。
- **名录与标签**：各有独立发布时间，不能统一改成高考年份。985/211 是历史名单身份。

## 3. 建立来源检查台账并下载

复制 `docs/SOURCE_LEDGER.example.json` 到本次报告目录的 `sources.json`，按真实结果填写；一个来源/附件/分页一条，可共用 `dataset` 分类。示例的 `pending` 不代表已检查。

记录：分类、数据年度、标题、实际 URL、官方发布日期（不明确则 null）、本次检查时间、下载时间、SHA256、归档位置、总页数/总记录数及其证据、状态、缺口说明。状态使用 `updated`、`unchanged`、`not_published`、`blocked`、`conflict`。`not_published` 需要成功检查官方目录的证据；403/429、超时不属于未发布。

已有下载器：

```bash
python scripts/crawler.py "$SOURCE_LIST" \
  --project-url https://github.com/kejun/xiangxue-gaokao \
  --out ".data-update/$RUN_ID/raw"
```

`SOURCE_LIST` 是实际 JSON 文件路径，格式为 `[{"url":"已核对的官方HTTPS地址","filename":"groups2026.pdf"}]`。下载器不是发现器；只支持其代码白名单中的域名，目前不含教育部政府域名。教育部来源需先核对 robots，再使用正常 HTTP 获取，或审查后扩展严格域名白名单。不得为绕过限制更换域名、代理或伪造身份。403/429 停止该源请求并记录阻塞；必要时用户可提供从官方合法下载的原文件。

现有 `fetch-metadata.py` 有固定 148 页、3 并发及简单 robots 判断，不能当作通用可靠下载器直接套用。执行前应改为正确解析 robots、串行限速、验证 HTTP/内容类型，并在首次访问限制时停止尚未发送的请求。不得跳过 robots 错误继续下载。

分页必须核对实际总页数、每页记录、末页、去重后的总量；缓存必须与本轮来源版本/哈希一致，不能以“文件已存在”视为最新。保存 PDF 时需检查响应实际是 PDF，而非报错 HTML。下载失败不得覆盖上次成功文件。

## 4. 适配解析器，再生成候选

当前脚本是 2026 快照导入器，有下列固定假设。执行前逐项审查，不允许仅修改年份字符串后运行。

| 脚本 | 当前假设 / 风险 | 更新要求 |
| --- | --- | --- |
| `parse-official.py` | 2024–2026、固定公告 URL、采集日 2026-09-12、PDF 坐标；重建 core 与 manifest | 实际年度、真实来源日期参数化；检查 PDF 原文与所有未解析行；先保留基线 |
| `import-plans.py` | 24 页、正文“共24页”、接口 115、采集日固定；清空专业目录；计划新学校可能触发外键问题 | 从官方证据确认页数/总量、导入学校并集、按明确计划年度写入；不移除完整性断言 |
| `import-school-regions.py` | 4 页、200 条/页、2026 数据 | 对照该年分页总量和官方地区，不用学校代码推测地点 |
| `fetch-metadata.py` | 148 页、缓存不检查新版本、简化 robots | 按第 3 步先修复下载与缓存行为 |
| `enrich-metadata.py` | 2,952 条、2026、147/39/112 名单与固定别名 | 新名录按实际总量校验；正式更名有证据；校区不合并、不继承本部地点 |
| `audit-data.mjs` | 固定版本 2026.09.12.2、审计日、2026 标签及限制文案 | 基于候选重新计算；版本仅在内容改变时更新，检查日与采集日分离 |
| `validate-data.ts` | 核心区间原为 500–600；部分年度假设固定 | 工作流已把核心区间扩为 500–650；年度迁移仍要审查全部固定年份 |

只针对已支持的 2026 输入格式，候选 worktree 内的导入顺序为：

```bash
RAW_DIR=".data-update/$RUN_ID/raw"
python scripts/parse-official.py "$RAW_DIR"
python scripts/import-plans.py "$RAW_DIR"
python scripts/import-school-regions.py "$RAW_DIR"
python scripts/enrich-metadata.py "$RAW_DIR"
# 先修正审计器的年份、版本、日期与计数，再运行：
npm run audit:data
```

输入文件约定：2024 组线/分段 HTML，2025/2026 组线/分段 PDF；PDF 的 bbox XML 必须从本次对应哈希的 PDF 重新生成，避免旧 XML 掩盖更新。计划 `majors-page1.html` 至实际末页，学校 `schools-page1.html` 至实际末页；名录 `meta-page*.html`，双一流 `double-first.txt`（来自核对过的 PDF），985/211 HTML。下一年度使用适配后的真实格式，不要求官方继续提供相同版式。

全量重建会丢失人工补全字段。解析后必须与基线逐条比对：恢复仍有证据且年度适用的 `data_note`、专业 `note`、规则与来源、标签和校区元数据。新来源冲突时记录决策；**既不能无条件覆盖，也不能无条件恢复旧值**。新增组的规则默认未核验。组代码相同但名称、选科、合作方式或专业组成改变时，历史不可自动连接。跨年代码变化还要处理浏览器已有收藏/志愿 ID 的迁移或失效提示，不能悄悄把旧志愿指向新组。

## 5. 生成差异并完成质量门禁

```bash
python scripts/data-update-report.py \
  --baseline ".data-update/$RUN_ID/baseline-core.json" \
  --out "docs/data-updates/$RUN_ID/changes.json"
python -m unittest discover -s tests -p 'test_*.py'
npm run validate:data
npm test
npm run build
```

离线报告助手只统计数据、缺口与新增/删除/变更 ID，**不联网、不证明最新、不自动批准发布**。`groups` 的嵌套字段变化需要进一步逐专业核对原值/新值。报告中以下项目必须有明确结论：

1. 学校、专业组、专业代码和分数段无重复，外键成立；计划学校与组线学校取有证据的并集。
2. 三年各自 500–650 每一分覆盖；累计人数单调、相邻分数人数一致；最高合并段不补精确位次。若未来官方只提供合并段，应先改模型与界面准确呈现，不降低检查后宣称完整。
3. 全部分页/原始总量匹配、未解析行逐条处置；不以“数量与上一版相同”证明完整。
4. `plan_verified` 只表示取得该组计划；`rules_verified` 与 `comparable` 有逐组证据。未知值保留 null / 待核验，不填 0 或默认肯定。
5. 所有删除、名称/选科/学费/计划数变化、已核验字段丢失、覆盖率下降都逐条解释，附官方来源；新年度总量可以变化，但不能无解释放行。
6. manifest 的 schools/groups/plan_major_records/plans_verified/rules_verified、各年记录数、三年匹配数及 audit 必须与候选重新统计一致。覆盖率使用同年度同批次计划为分母，不把历史任意一年有组线当成本年度匹配。
7. 检查时间使用真实执行时间；只有重新下载核验过的记录更新采集日期。没有新内容时保留数据版本，仅提交来源检查报告。
8. 浏览器检查 500、550、600、650 分、北京优先、专业＋地区组合、每页20项、详情返回保留分页、选科不符、计划缺失、沙盘加入与风险提示、明暗主题。涉及离线缓存改动则验证版本更新与离线重载。

任何测试失败、来源冲突未处理、候选记录被截断：停止发布，保存失败报告。数据不能因为构建能通过就被视为正确。

## 6. 更新报告、提交、CI 与部署

复制 `docs/DATA_UPDATE_REPORT.template.md` 为 `docs/data-updates/<run-id>/REPORT.md`。填入每类实际年份、来源状态、前后数量与覆盖分母、全部新增删除/缺口、测试结果、复核结论、提交和上线状态。不上传包含登录参数的 URL、个人数据或 Token。

将候选改动、来源台账、差异报告、必要解析器适配和测试一起提交；公开原始附件前确认适宜再分发，无法公开则保留官方 URL、SHA256 和受控归档说明。推送更新分支并检查 GitHub Actions。如果用户授权直接更新默认分支，基于最新默认分支合并通过检查的候选，禁止 force push；如果项目要求 PR，则创建完整 PR。CI 失败不能发布。

Vercel 当前正式地址为 `https://xiangxue-gaokao.vercel.app`。仓库有从源码构建的 `vercel.json`。不要假设 GitHub 已与 Vercel 自动关联：先检查项目链接与现有部署方式；已关联则等待该提交部署，否则按已授权凭据将已验证构建部署到现有项目。不得新建同名项目或把账户凭据存入源码。

发布后核对：部署状态 READY、首页可访问、线上 `/data/core.json` 与已验证构建 SHA256 相同、manifest 版本正确、关键交互通过。构建日志中的 URL 不等于验证完成。将提交号、部署标识和验证结果补入报告（可单独报告提交）。部署失败则明确“仓库已更新、线上未更新”；需要回退时使用上一已验证部署，并对数据提交做可审查 revert，禁止重写公共历史。

## 7. 没有更新、部分更新、失败分别怎么收尾

- `no_change`：所有应查类别已成功检查，无官方新内容；提交检查报告，不改采集日和数据版本。
- `partial`：明确说明哪些已更新、哪些仍旧或未发布；未完成项不能影响已发布数据的正确解释。缺一个必要分页不能视为可发布的部分表格。
- `blocked`：写具体来源/解析/校验/权限问题、完成的工作、保留的数据版本和下一步。不要反复尝试被限制的站点。
- `updated`：报告“已更新到各类最新可核验官方版本”，列出实际年份与剩余缺口；不承诺不存在未知项。

## GitHub 自动化的作用

`.github/workflows/check.yml` 对提交与 PR 执行校验、测试和构建；增加的 `data-quality.yml` 可手动触发，产出数据盘点工件。它没有 AI 检索、源站交互或解析自修复能力，不会更新生产数据，也不需 GitHub/Vercel Token。这与 Agent 执行的完整更新工作流是两层职责。

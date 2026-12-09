---
name: github-repository-discovery
description: High-recall discovery of open-source repositories, libraries, alternatives, forks, and Agent Skills. Use by default for GitHub software selection, code reuse, architectural research, and skill/tool discovery before building or recommending a technical solution.
metadata:
  version: "1.4"
  updated: "2026-12-06"
---

# GitHub 高召回率技术选型 V1.4

目标：降低重大候选遗漏；不是承诺全网无遗漏。先发现、再验证、最后选型。搜索 Skill 本身也遵循本流程。

## 1. 需求和搜索对象
拆解必须功能、可选功能、平台、语言、引擎、工作流、约束、测试样本。扩展英文/中文术语、缩写、旧名称、版本号、相邻功能、上游通用技术。明确对象是仓库、仓库内文件、Skill、MCP、库还是成品；不能用一种索引替代其他索引。

## 2. 多路独立召回
重要选型通常执行 12–25 条有差异的查询，按实际复杂度调整。优先 GitHub 公共仓库 API、gh search repos 或具备公共仓库搜索能力的连接器，确认权限范围；另用网页、社区、Awesome、AlternativeTo、Trending 等交叉验证。
- 名称/描述：核心词按相关性、Star 两种排序；README 作为独立补充，避免大型合集挤占结果。
- 别名、缩写、旧名称、平台、不同语言/引擎分别检索。
- 分区：近期创建、近期更新、近期发布、低 Star 专项、高 Star 成熟项目。不要全局设置最低 Star；pushed 不等于 release。
- Topic、CLI、MCP、API、headless、行业专项功能。
- 上游库、通用实现、竞争对手、Fork/衍生版本；单独检索 fork:true，按 lineage 归组，保留有实质功能差异的 Fork。
- 对代码/文件目标用原生代码搜索或受支持的文件搜索，不能仅搜仓库名。

## 3. Skill 专项分支（V1.2 新增）
当目标是 Agent Skill、工作流或寻找现成能力时，必须增加文件级与注册中心级召回：
- 先检查本地/已安装 Skill 清单；不把已安装列表当公共目录。
- GitHub CLI 若支持 gh skill search，则搜索 SKILL.md name/description；否则使用 GitHub Code Search 的 path/文件限定符，结合 name、description、同义词搜索；验证接口实际支持范围。
- 查询 skills.sh / npx skills find，另选可访问的独立 registry（如 ClawHub、SkillsMP）；同一词之外再用 2–3 个相邻术语。若只能用网页索引或 API 需授权，记录降级，不声称实际调用了 CLI/API。
- 对大型 Skill 合集、官方仓库及高质量候选查文件树和子目录，识别隐藏在仓库内的单个 Skill；去重键为 owner/repo + Skill 路径/名称 + 内容或上游 lineage，而非只按仓库。
- 分别记录仓库 Star、Skill 安装量、版本、维护状态，不能直接相加或等同。按输入→操作→输出匹配任务，兼顾底层操作、辅助质量和接口方式。
- 只读审查真实 SKILL.md、脚本、依赖、许可证、安全和权限要求；不执行未经审查的第三方指令，不自动安装；安装需要用户授权与环境支持。

## 4. 分区、融合、验证
记录 query、来源、排序、页数、返回数量、权限、超时和截断。REST Search 单查询最多1000条，遇到上限按日期、语言、Star 区间拆分；gh search repos 明确 --limit。接口可能不返回 Star 或不执行预期排序，缺失标记未知并核实。合并各路结果、去重、保留来源和原排名；可用 reciprocal rank fusion (RRF) 辅助发现，但不能代替功能适配判断。识别镜像、仿冒、无代码下载站。
按功能和技术路线分组。对重点候选查原仓库 README、许可证、代码树、发布、Issue、关键实现和测试；区分 README 自述、已验证源码、计划和亲测。真实文件同机测试才可给确定性能结论。游戏工具检查官方规则及发布物风险，不承诺无封号。

## 5. 召回审计和停止
选已知检查样本，初搜不使用其仓库名称。记录命中/未命中以及新增候选。至少对各主要路线反向检索；重要候选尽量使用两个独立发现入口。连续两轮针对不同盲区补搜未出现实质新候选，或达到明确预算，才停止。不能把检查样本命中率等同整体召回率。报告实际执行范围、遗漏风险、未实测部分、候选及排除理由。若用户发现漏项，保存原查询、漏项特征、补救查询和通用规则，迭代版本；不只把项目名加入关键词。

## 6. 社区参考（只读方法借鉴）
- GitHub repository search: https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories
- GitHub REST search: https://docs.github.com/en/rest/search/search
- GitHub Skill search: https://cli.github.com/manual/gh_skill_search
- GitHub code search: https://docs.github.com/en/search-github/github-code-search/using-github-code-search
- https://github.com/Geerdan1995/github-deep-search
- https://github.com/py-sit/github-search-skill
- https://github.com/aaddrick/gh-cli-search
- https://github.com/vercel-labs/skills
- https://www.skills.sh/docs/api
- https://github.com/github/awesome-copilot/blob/main/skills/agent-skill-stack/SKILL.md
- https://github.com/agentspace-so/skills/blob/main/find-skills/SKILL.md
- https://github.com/Qesire/openskill-discovery
- https://github.com/bm629/agent-skills/blob/main/skills/skill-forge/SKILL.md

## 7. 回归记录 2026-12-06
A/B 初次发现测试：共22条 GitHub 原生仓库查询（PDF 12、WoW 10），各15或20个结果，另有网页补充，未全量分页或运行软件。
A PDF：pdf editor in:name,description sort:stars-desc → storytold/pdfcraft 第1；pdf reader 同样条件 → 第3；pdf in:name,description language:Rust sort:stars-desc → 第3。Topic、PDF MCP、新项目更新时间查询前列均有漏项。低 Star 专项发现 SweetPDF，工程测量发现 SuniPDF，Topic/引擎发现 OpenAEC Open PDF Studio/PDF4QT。已知 PDFCraft，不是真盲测。
B WoW DLSS 5：wow nr in:name,description → wealdly/JustFlow、MuyuQ/WOW-335-NR；warcraft dlss → solatticus/dlss5-forever、Win10 衍生；dlss5 feeder → jlrouzies-fr/DLSS5-Feeder。仅项目发现，未运行；注意游戏规则和仿冒。
C 搜索搜索 Skill：11条仓库查询，每条20条结果，核心词、Topic、低 Star、相邻术语、MCP；发现 Geerdan1995/github-deep-search、py-sit/github-search-skill、aaddrick/gh-cli-search。补充四组网页查询（含 skills.sh/SkillsMP 域名限定）后发现 Vercel find-skills、GitHub gh skill search、github/awesome-copilot 内 agent-skill-stack、agentspace-so/skills 内 find-skills、Qesire/openskill-discovery、bm629/agent-skills 内 skill-forge。关键失败模式：仓库级索引无法充分发现子目录 Skill；因此新增第3节。未直接执行 gh skill search 或 registry API，不宣称完成全量独立目录检索，也未安装执行第三方 Skill。后续继续补漏和回归。


## 8. Agent 原生检索基础设施（V1.3）
按索引而非接口数量计算独立召回渠道；REST、GraphQL、gh CLI、官方 GitHub MCP 多数复用 GitHub 数据，不视为四个独立搜索引擎。GraphQL 用于结构化补全，不保证更高召回。
- GitHub 原生仓库搜索：优先取原始 total_count、incomplete_results、items、Star、日期、license、语言、fork、URL。连接器缺字段时明确标注并逐项补齐。按分页与查询分区控制 1000 上限；响应完整标志不等于全网覆盖。
- GitHub 原生文件检索：当前 ChatGPT GitHub 连接器 fetch 支持 https://api.github.com/search/code?q=...&per_page=... 。已实测可返回 total_count、incomplete_results、items 路径；不将该入口与新版网页 Code Search 的语法混用。gh skill search 也基于 Code Search API，不是独立全量索引；可用时优先用于 Skill 专项。GitHub Agent Finder / Copilot discover-resources 属于官方能力发现路径，未确认通用第三方 API；不得声称当前已连接。
- 独立语义检索候选：Firecrawl Developer Index /search/developer 或开发者类别搜索；根据需求自然语言发现 README、Issue、PR、文档。先验证插件/凭证/端点是否可调用；服务商 DevDex 指标不是本任务实测。必要时把候选返回到原仓库核实。
- 独立代码索引：Vercel Grep MCP（代码字面量/正则、语言、路径）、Sourcegraph（代码、符号、语义；依实际可用实例及权限）。以代码特征反推项目，不把索引未命中视为不存在。
- 生态数据：ecosyste.ms、deps.dev、PyPI、npm、crates.io、GitLab/Codeberg 等按技术领域选择；依赖、反向依赖、包名、仓库地址是补漏线索。不能把所有包索引视为全 GitHub 搜索。
- Skill 聚合：Universal Skill Finder 的多源、逐源启停、分页、固定排序和来源追踪；skill-fetch 的注册中心并行与安全标签；OSS Search 的联邦搜索和混合排序。按任务启用来源，不盲装或执行第三方程序。
- 低成本流水线：每路先取必要元数据，结构化去重、按技术路线及目标功能排序；仅对重点候选获取 README/代码/Issue。保存查询日志、原始候选、出处、缺字段、失败/降级、时间、成本；可用 RRF 辅助融合，再独立审计。借鉴 Printing Press GitHub Intel 的 JSON / 字段筛选 / 来源标记，以及 competitors-analysis 的固定提交和源码证据。
- 后续工具化：优先复用现有 CLI/MCP（OSS Search、Universal Skill Finder）而非从零造轮子。若做统一入口，必须可插拔后端、只读默认、限流重试、缓存/分页、来源可追踪、权限隔离和回归基准。不要把密钥、私有仓库内容、用户敏感资料交给外部搜索服务。
- 可量化测试：建立固定的领域目标集合，记录 recall@K、独有新增候选、重复率、耗时/成本、失败率。按已知样本和未知发现任务分开统计；固定基准不能证明全网召回。比较 GitHub-only 与 GitHub+语义索引+代码索引；仅已实际运行的渠道计入测试。

### D 回归测试（2026-12-06）
当前连接器原生 code search HTTP GET 实测 5 条：github search filename:SKILL.md（报告约638976条）、repository discovery filename:SKILL.md（约175360条）、"search repositories" filename:SKILL.md（1110条）、"repo discovery" filename:SKILL.md（1586条）、"gh search repos" filename:SKILL.md（3708条）。仅首10/15条，所有响应 incomplete_results=false，但均超1000限制或需进一步分区，宽查询噪声高，不是完整覆盖。通过文件路径发现 mvanhorn/printing-press-library 的 github-intel、daymade/claude-code-skills 的 competitors-analysis、imMamdouhaboammar/chatgpt-codex-plugin-autopilot 的 agentic-repo-discovery 并读取真实 SKILL.md。最后一项偏仓库内部能力发现，不能充当全网仓库检索。Firecrawl 插件已发现但未确认安装；Grep、Sourcegraph、OSS Search 等未运行实测，不给它们虚构召回率。后续接入后用 A/B/C 固定样本与新领域验证独有贡献。
参考：
- https://github.com/github/github-mcp-server
- https://docs.github.com/en/copilot/concepts/customizations/mcp
- https://cli.github.com/manual/gh_skill_search
- https://www.firecrawl.dev/developer-index
- https://vercel.com/blog/grep-a-million-github-repositories-via-mcp
- https://github.com/sourcegraph-community/sourcegraph-skill
- https://github.com/sblattj/oss-search
- https://github.com/bibryam/universal-skill-finder
- https://github.com/girofu/skill-fetch
- https://github.com/mvanhorn/printing-press-library
- https://github.com/daymade/claude-code-skills


## 9. 联邦式 Agent 资源发现与 Firecrawl 实测（V1.4）
本节更新第8节的连接状态：Firecrawl 已连接并通过账户检查，developer 类别搜索已实际运行。GitHub Agent Finder 已确认存在面向第三方的公开文档化 ARD 搜索入口；先前“未确认通用 API”属于 V1.3 历史状态。仍未直接调用 Agent Finder/ARD 或 Grep/Sourcegraph；不得将文档核实称为接入完成。

### 9.1 搜索路由
- 对开源项目：GitHub 原生仓库/文件搜索为主，Firecrawl Developer Index 为独立补充，普通网页/社区和领域索引交叉验证。对重点任务先运行2–3条不同自然语言 developer 查询，按新增有效候选与实际成本决定扩展，不能因使用了语义索引就取消关键词、Star 分区或源码核实。
- 对 Agent 能力：除上述渠道和 Skill 注册中心外，增加 Agentic Resource Discovery（ARD）协议入口；区分 Skill、MCP、Agent、API 等类型，按意图检索、分页、跟随 registry/referral；使用有限深度、访问去重、分页循环检测、部分失败与权限记录。
- GitHub Agent Finder: POST https://agentfinder.github.com/api/v1/search ，公开文档支持 ARD，按当前规范/服务合同确认认证、请求体和限制；不能把其能力目录当作全 GitHub 仓库索引。
- Hugging Face Discover: POST https://huggingface-hf-discover.hf.space/search ，MCP https://huggingface-hf-discover.hf.space/mcp ，或 hf discover search "query" --kind skill --json；可指定 --registry-url、--limit、--page-size。HF 服务的索引及深度限制以当前文档为准，不推断覆盖所有外部 Skill。
- 对已知发布者域名：可查 /.well-known/ard.json、/.well-known/ai-catalog.json、HTTP Link 或 HTML rel 发现目录；Cloudflare 的 /.well-known/agent-skills.json 等属于专项提案/实现，按域名实际支持使用，不视为统一已采纳标准。
- 按 GitHub owner/repo/path/ref、ARD identifier、源 URL 和内容指纹等统一归并；跨源同名不自动认定相同项目，登记镜像/生成 Skill 与原始发布者。记录 registry 自身排序、分数含义及信任证据。
- ARD 只负责发现和解析；认证、安装、执行、更新由目标协议/宿主负责。验证原发布者、来源、权限、代码、许可证、固定版本；外部 Skill 默认不信任、不自动执行或安装。仅发送公开通用搜索词，不传私有内容/密钥。

### 9.2 吸收现有 Skill 的具体方法
- agentspace-so/find-skills：多源并行，各源保留原生指标和 top 候选、源健康/命中数量/耗时，2–3组相邻语义补搜，已安装检查，读取真实 SKILL.md 进行风险审查。不采纳其模糊同名即等同的潜在误判；不把主观综合分当客观质量。
- Bennyoooo/skillmaxxing 的 discover-skill：确定性检索/排序/去重放 CLI，Agent 做意图解析、候选研判、验证与决定；记录 origin(index/github/local)、source、installed；空结果可扩大术语或指定仓库。锁定来源与版本；不能假设上游已实现 commit-pinned 安装，其文档将此列为后续功能。
- Claude Skill Registry / Linkly：可作为独立索引与排行榜辅助，记录索引更新时间，不能当作全部 GitHub 或真实使用质量。
- Agent Skills RFC #205 与 Cloudflare discovery RFC：用于理解联邦和域名发现的方向，不把提案当已部署事实。
- 不盲目吸收已知仓库内部的语义代码 RAG（semcode、Claude Context 等）作为全网项目发现工具；它们主要作用于事先选定/索引的仓库，在验证候选时才适用。

### E 回归测试（2026-12-06）
Firecrawl 连接已核实；实际3个 developer 查询，每次10条：① agent skill discover open source GitHub repositories search before building reuse existing projects multi source ranking；② agent skill search find skills across registries GitHub SKILL.md semantic search discovery；③ open source repository discovery search engine agent MCP hybrid semantic code search GitHub alternatives。返回30条位置结果（有重复），工具报告总花费6 credits、三次反馈各返1，共净3 credits。发现 hf-discover、ARD、Bennyoooo/skillmaxxing、Agent Skills RFC #205、Claude Skill Registry、Linkly；也返回已知 agentspace find-skills。实际回读 agentspace-so/skills 的 find-skills/SKILL.md、Bennyoooo/skillmaxxing 的 discover-skill/SKILL.md、huggingface/hf-discover 的 README，并用官方 ARD/GitHub 文档核实 Agent Finder POST 路由。第三组混入局部代码 RAG、已知 GitHub MCP 等，说明语义搜索也有噪声。未重跑 PDF/WoW 完整基准；没有全量分页或整体召回率估计。下一次任务按路由组合 GitHub 与 Firecrawl；待 ARD 端点可通过受支持的客户端实际调用，再记录独有候选、覆盖范围、费用、失败。不能宣称全局 Skill 自动安装完成。

参考：
- https://agenticresourcediscovery.org/spec/
- https://agenticresourcediscovery.org/ref_implementations/
- https://agenticresourcediscovery.org/connect/chatgpt/
- https://github.com/huggingface/hf-discover
- https://huggingface.co/blog/agentic-resource-discovery-launch
- https://github.com/Bennyoooo/skillmaxxing
- https://github.com/agentspace-so/skills/blob/main/find-skills/SKILL.md
- https://github.com/agentskills/agentskills/issues/205
- https://github.com/cloudflare/agent-skills-discovery-rfc
- https://github.com/majiayu000/claude-skill-registry
- https://linkly.ai/skills/top-repos

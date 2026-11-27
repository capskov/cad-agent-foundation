# 自主扩展执行：Core Console 的 AutoLISP 候选

原生 MCP／CLI 仍用于现有能力和正在编辑的受控工作图。Agent 碰到功能缺口，可以写一小段 AutoLISP，在独立的已保存副本上完成并读回。任务无需安装 MCP 连接器，也不占用正在操作的 AutoCAD 窗口。当前是源码候选，正式 beta.3.30 保留。

Claude CAD 的可借鉴之处是少量直接入口、短脚本、先看真实对象和结束后复查。其项目采用 Core Console、临时脚本和备份。这里在原始 DWG 旁独立选取源图，将实际运行对象复制到私有作业目录，不覆盖输入。Core Console 使用 Autodesk 原生程序，不重新实现 DWG。候选没有调整 SECURELOAD 或 TRUSTEDPATHS，也没有开放远程 MCP 任意脚本工具。

- [Claude CAD Skill](https://github.com/xy425yi/claude-cad-skill/tree/main/skills/cad-edit)
- [Autodesk Core Console 文档](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Core-Console/files/AUTOCAD_CORE_CONSOLE.html)

## 最短使用路径

准备一个已保存、已关闭的 DWG，再准备一个确认内容可信的本地 .lsp。中文 LISP 用 CP936／GBK、无 BOM 保存。下例在空白图新建一条线。

```lisp
(entmake '((0 . "LINE") (10 0.0 0.0 0.0) (11 5.0 0.0 0.0)))
```

```powershell
.\foundation.cmd run-lisp --workspace C:\CAD-work\scratch-job --request-id draw-line-01 --source C:\CAD-work\seed.dwg --lisp-file C:\CAD-work\line.lsp --expect LINE=1 --trust-lisp
.\foundation.cmd lisp-status --workspace C:\CAD-work\scratch-job --request-id draw-line-01
```

默认选择 AutoCAD 2026。要用 2022，增加 `--cad "C:\Program Files\Autodesk\AutoCAD 2022"`。工作目录用 ASCII 路径，独立于原生工作会话。每次用新请求编号启动一项新任务。超时或中断用原编号查记录，不重放。可传 `--source-sha256` 核对事先确认的源图身份。`--expect TYPE=count` 可重复，表示保存后的图中指定类型的对象总数。先用只读查询或查看图纸定位实际对象，避免盲猜句柄。

成功时只输出作业目录里的 DWG。后续如需继续，可用哈希仍一致的已验证作业输出开启新请求。交付前按任务另做对象属性、几何或实际图面复查。

## 回执和保护

- 做源图、初始副本和实际打开路径核对。禁用此入口直接处理受管工作图、显式锁住的源图和未验证的作业产物。已有原生请求状态不明时，先走原请求核对。任何替代路径都不能用来重试同一项状态不明的改图。
- 包装器只有在脚本返回成功且文档路径一致时才保存。随后独立只读重开副本，比较实体总数和指定类型数量。未指定类型时只比较总数。这些是明确的观察项，同数量改位、改字和对象关系变化可能检测不到；更强的核验仍交给任务需要的原生读回或看图。
- 错误、超时、路径不一致或读回失败均不返回可交付输出。保存前后可观察到的内存状态、磁盘哈希和原图哈希分开记录。脚本若自行提前保存，副本可以留有部分结果，错误仍成立。中断后如果回执停在 running，执行状态未确认，需要查看原请求文件和进程。
- `--trust-lisp` 是本地明确启用。Core Console 以当前用户权限运行，独立 DWG 副本不构成操作系统沙箱。只执行自己审查过的脚本，脚本不得另行打开、保存原图，或改动其他文件。已测试的是标准 DWG 对象、原生实体函数和无交互命令；ActiveX、模态对话、带相对外参的图集和复杂加载链不在首版覆盖范围。不要把控制台结束码单独当作成功。

优先从两个真实场景中积累复用价值，再考虑添加可选的句柄／属性核验、已审核库加载和受控 .NET 扩展。临时签名与加载放在独立授权路径；不需要把动态赋予能力变成对模型名称的许可表，也不需要把业务知识写进底座。

## 原生回归

复现入口为 [verify-native-lisp-job.py](../scripts/verify-native-lisp-job.py)，分别传入对应版本的安装目录、空白 ISO 模板和新测试目录。只使用合成 LINE，不包含工程图。详见 [实机证据](LISP-JOB-NATIVE-EVIDENCE.zh-CN.md)。

## Agent 遇阻后的决策

遇阻先核对用户指的任务、当前图纸版本和协作现场。注意同名旧图、未保存的人工修改、命令或布局被切换等可能性。确认属于接口缺口且原写入未发生后，再用授权副本或其他适用的原生手段继续。已提交的操作从读回或保存继续，未确认的操作沿原请求核对，期间继续完成其他独立步骤。默认由 Agent 按证据选择路线，无须为可逆、已授权的切换再次询问。见 [底座的遇阻续作指导](../AGENTS.md#遇阻时先核对协作现场再继续推进)。

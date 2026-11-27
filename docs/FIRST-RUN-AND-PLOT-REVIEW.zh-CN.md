# 第一次跑通与出图复查

以下入口目前在候选源码中。正式 beta.3.30 仍按它的版本说明使用。

第一次可以把这句话交给你的 Codex 或 Claude Code：

> 用 CAD Agent Foundation 在安装好的 AutoCAD 上跑一次自带样图。把生成的 DWG 路径、保存后读回结果发给我。不要用我的工程图做试验。

在完整解压的候选运行包或候选源码目录中运行：

```powershell
.\foundation.cmd first-run
```

只需要本机 Windows、Python 和兼容的 AutoCAD。命令自动找 2026 的标准 ISO 模板，复制到新目录，画一条线，保存，再通过独立 Core Console 只读重开核对。回执中的 `output` 是样图 DWG，源模板不改。这个自检不注册 MCP，也不启动 AutoCAD 窗口。若 AutoCAD 安装在别处，用 `--cad`；若找不到模板，用 `--template`；默认临时路径含非 ASCII 字符时，可用 `--workspace C:\CAD-work\samples`。做正式图修改或实时看图时再按快速入门设置底座。

## 比对两次出图

对同幅图分别用相同纸幅、方向、视窗、比例和 CTB 出 PDF。安装可选依赖后运行：

```powershell
python -m pip install "PyMuPDF>=1.24,<2"
.\foundation.cmd pdf-compare before.pdf after.pdf --out C:\CAD-work\plot-review-01
```

输出 `overlay.png` 和 `report.json`。红色是旧图有而新图减弱或去掉的部分，蓝色是新图增强或新增的部分。JSON 列出按纸面位置配对后的文字改动、缺失和新增，位置单位是 PDF 点。多页 PDF 可用 `--before-page` 和 `--after-page` 指定页码。两图形尺寸或方向不一致时退出，让 Agent 先检查出图设置。它不自动配准，也不判断哪些改动属于设计意图。SHX 转曲和扫描图上，文字可能不可提取，仍能看叠图。出图前后的 DXF 或 DWG 实体核验继续用原工具，PDF 对比仅按任务选用。

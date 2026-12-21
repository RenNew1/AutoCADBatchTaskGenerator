# AutoCAD 批处理任务生成器 (AutoCAD Batch Task Generator)

[![CI](https://github.com/RenNew1/AutoCADBatchTaskGenerator/actions/workflows/ci.yml/badge.svg)](https://github.com/RenNew1/AutoCADBatchTaskGenerator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![AutoCAD 2014+](https://img.shields.io/badge/AutoCAD-2014%2B-red.svg)](https://www.autodesk.com/)

![GUI 界面](docs/images/gui-en.png)

基于 **AccoreConsole + AutoLISP + SCR** 的无人值守 CAD 图纸批处理框架。
全程后台静默运行、不弹出 CAD 窗口，支持高并发、断点续跑、单文件异常隔离、
原文件零改动与自动备份，实现文档所述 10 大批处理功能。

> 技术选型定论 (固定不可改)：全部功能基于 AccoreConsole + AutoLISP 二次封装，
> SCR 仅作底层辅助指令；所有批量任务统一后台静默运行。

**完整文档索引**（范例项目：开发过程、测试、排障、扩展模块）：[docs/README.md](docs/README.md)  
快速上手：[docs/QUICKSTART_5MIN.md](docs/QUICKSTART_5MIN.md)

**Windows 安装包**：在开发机上执行 `.\installer\build_installer.ps1`，产物在 `release/`（zip；若已安装
[Inno Setup 6](https://jrsoftware.org/isinfo.php) 则另有 `Setup.exe`）。详见 [docs/PACKAGING.md](docs/PACKAGING.md)。

---

## 1. 架构

```
调度层 (Python)                        CAD 执行层 (accoreconsole.exe)
────────────────                       ──────────────────────────────
遍历 DWG ─ 备份 ─ 生成 per-file .scr ─▶ 加载 acb-common.lsp + 模块 .lsp
   ▲                                     └─ 读取 *acb-params* ─ 执行 CAD 操作
   │  解析 ACB-STATUS OK/FAIL              └─ QSAVE / SAVEAS / 导出 PDF·数据
   └─ 记录日志 ─ 断点续跑 ─ 汇总报表 ◀──── 输出 图纸/PDF/数据 + 日志
```

- **调度器** ([acbatch/](acbatch/))：遍历、备份、脚本生成、进程调用、并发、日志、续跑、报表。
- **共享库** ([script/acb-common.lsp](script/acb-common.lsp))：参数读取、日志、静默错误处理、状态标记、布局/块/文字工具。
- **功能模块** ([script/](script/) 的 `m01`~`m10`)：10 大功能的 AutoLISP 实现。
- **SCR 模板** ([scr/](scr/))：底层指令参考模板 (真正运行的 scr 由调度器生成)。

## 2. 目录结构 (强制规范)

| 目录 | 用途 |
|------|------|
| [script/](script/)  | 自定义 LISP 功能脚本 (按功能模块分) |
| [scr/](scr/)         | 基础 SCR 底层指令模板 |
| [config/](config/)   | 配置文件 (打印样式 / 图层标准 / 字段映射 / 流程) |
| [log/](log/)         | 执行日志、异常报表、差异对比、LISP 明细、续跑状态 |
| [output/](output/)   | 输出：处理后图纸 / PDF / Excel 报表 |
| [backup/](backup/)   | 原文件自动备份 |
| [input/](input/)     | 待处理图纸 (可在 settings.json 指向任意目录) |

配置与代码分离、日志独立存储、模块可单独调用亦可流水线批量调用。

## 3. 环境准备

1. **AutoCAD 2014+** (含 `accoreconsole.exe`)。硬性要求：低于 2014 拒绝运行。
2. **Python 3.9+**。
3. (可选) `pip install -r requirements.txt` —— 仅模块 8 导出 Excel、模块 5 读取
   Excel 时需要 `openpyxl`；未安装则模块 8 自动回退为 CSV。

在 [config/settings.json](config/settings.json) 设置 `accoreconsole_path`
(留空则自动探测常见安装路径)。先运行体检：

```bash
python -m acbatch doctor
```

## 4. 使用

### 4.1 图形界面 (推荐)

```bash
python -m acbatch gui
```
或直接**双击** [启动界面.pyw](启动界面.pyw)。

界面中：选择功能模块 → **交互式浏览选择**输入/输出/备份目录 (每次运行自定义，不写死) →
勾选选项 (备份/递归/断点续跑/并发/超时/试运行) → 点"运行"，日志实时显示。
另有"环境检测""清除续跑记录""编辑模块参数""打开输出目录""停止""帮助"按钮；界面会记住上次的目录与选项。
模块业务参数 (打印样式、图层映射等) 仍在 `config/<模块>.json` 中，可点"编辑模块参数"直接打开修改。

界面默认**英文**，右上角"语言"可切换 **English / 中文 / 日本語 / 한국어** 四种界面。
完整帮助见 [HELP.md](HELP.md)，或点界面"帮助"按钮查看内置快速指南。

### 4.2 命令行

```bash
python -m acbatch list                 # 列出全部 10 个功能模块
python -m acbatch doctor               # 检测环境与目录
python -m acbatch run m01              # 运行模块1：批量打印/PDF 导出
python -m acbatch run m03 --dry-run    # 预演：只列待处理文件
python -m acbatch run m02 --set input_dir=D:/dwgs --set max_workers=4
python -m acbatch reset m03            # 清除模块3断点续跑记录，全量重跑
```

- `--set key=value` 覆盖任意 [settings.json](config/settings.json) 配置项，可多次。
- 每个模块的业务参数在 `config/<模块配置>.json` 中调整 (见下表)。
- 输出图纸镜像输入目录层级写入 `output/`；原文件默认零改动 (备份在 `backup/`)。
- 二次运行自动跳过已成功文件 (断点续跑)；只处理新增/改动图纸。

## 5. 十大功能模块

| id | 功能 | 模式 | 业务配置 |
|----|------|------|----------|
| m01 | 批量打印 / PDF 导出 | 只读 | [plot_styles.json](config/plot_styles.json) |
| m02 | DWG 版本批量转换 (含 DXF 互转) | 转换 | [version_convert.json](config/version_convert.json) |
| m03 | 图纸批量修复 (AUDIT) 与清理 (PURGE) | 修改 | [repair.json](config/repair.json) |
| m04 | 图层标准化统一 | 修改 | [layer_standard.json](config/layer_standard.json) |
| m05 | 图签属性批量编辑 (对接 Excel) | 修改 | [field_mapping.json](config/field_mapping.json) |
| m06 | 文字查找替换与样式统一 | 修改 | [text_replace.json](config/text_replace.json) |
| m07 | 外部参照 (Xref) 处理 | 修改 | [xref.json](config/xref.json) |
| m08 | 图纸数据提取导出 Excel | 只读 | [extract_fields.json](config/extract_fields.json) |
| m09 | 布局与样式清理 | 修改 | [cleanup.json](config/cleanup.json) |
| m10 | 合规检测 + 自动化流水线 | 修改 | [pipeline.json](config/pipeline.json) |

**运行模式**：`只读` 不动原图 (导出 PDF/数据)；`修改` 在 `output/` 副本上就地修改并保存；
`转换` 打开源另存到 `output/`。设 `overwrite_source=true` 可直接改源文件 (不推荐)。

## 6. 工作原理要点

- 调度器为每张图纸生成一个 per-file `.scr` (存 `log/.run/`)，内容为：
  设置全局参数 → 加载共享库 → 加载模块库 → 调用入口函数。
- LISP 入口经 [acb:main](script/acb-common.lsp) 包装：捕获所有异常，成功输出
  `ACB-STATUS OK`、失败输出 `ACB-STATUS FAIL <原因>`，调度器据此判定并记录。
- 单文件报错/超时/损坏 → 记入异常清单，**不中断**整体批量任务。
- 每次运行在 `log/` 生成带时间戳的 `.log` + `.report.json`(成功/失败/跳过/耗时)
  + `.errors.log`(异常文件清单)；LISP 明细日志在 `log/lisp/`。

## 7. 模块 5 对接 Excel

在 [field_mapping.json](config/field_mapping.json) 设 `data_source` 指向 Excel/CSV，
`key_column` 为用于匹配图纸的列 (默认按文件名匹配)，`columns` 为需回填的图签属性标签，
`global_fields` 为所有图纸统一填写的字段。Python 侧按图纸匹配数据行后注入 LISP 回填。

## 8. 已验证

已在 **AutoCAD 2027 accoreconsole** 上实跑验证：
- **m01** 批量 PDF 导出：成功生成 PDF (─PLOT 应答序列已按 2027 校准)。
- **m03** 修复清理：AUDIT+PURGE，输出体积减小并保存。
- **m04** 图层标准化：`墙线→A-WALL`、`轴线→A-GRID` 改名成功，空图层清理生效。
- **m08** 数据提取：提取图纸信息并汇总导出。
- **m10** 合规流水线：清理→修复→图层→合规校验 全流程执行并出报告 (内含 m06/m09 逻辑)。
- 断点续跑正确跳过已处理文件；单文件异常隔离生效。
- 框架已针对 accoreconsole 的实际行为做了适配 (见下)。其余模块 (m02/m05/m07)
  复用同一套已验证的底层机制。

## 9. 实现要点与注意事项

已自动处理 (无需干预)：
- **SECURELOAD**：生成脚本首行置 `SECURELOAD=0`，否则 accoreconsole 无人应答会以
  "File load canceled" 拒绝加载本项目 LISP。
- **输出编码**：accoreconsole 以 UTF-16LE 输出，调度器已自动识别解码。
- **无 COM**：accoreconsole 下 `(vlax-get-acad-object)` 不可用，全部功能改用纯 DXF
  实体 API (entget/entmod/字典遍历)，不依赖 ActiveX。

需留意：
- **中文文本文件输出**：AutoLISP 的 `write-line` 按系统代码页编码。**中文 Windows (GBK)**
  下日志/数据/PDF 名中的中文正常；非中文语言环境下会写成 `\U+XXXX` 转义 (功能不受影响)。
  目标客户为中文企业环境，正常。
- **图纸生成脚本编码**：含中文图层名/替换文本时，若 AutoCAD 读取乱码，可在
  settings.json 设 `"script_encoding": "mbcs"`。
- **`-PLOT` 应答顺序**：m01 的序列已按 **AutoCAD 2027** 实测校准 (无"着色打印"提示，
  含"线宽随比例/先打印图纸空间/隐藏图纸空间对象"三问)。其他版本若报错，查看
  `log/lisp/m01/` 命令回显，微调 [script/m01-plot-pdf.lsp](script/m01-plot-pdf.lsp) 应答序列。
- **`SAVEAS` 应答顺序** (m02) 同样随版本略有差异，未在真机验证，首次运行请核对。
- 首次大批量运行前，建议先 `--dry-run` 确认清单，并在小批样本上验证参数。

## 10. 许可与来源

面向工程企业图纸批处理场景实现；需求概览见
[docs/requirements/SPEC_SUMMARY.md](docs/requirements/SPEC_SUMMARY.md)。

源代码以 [MIT](LICENSE) 许可发布。贡献与安全说明见 [CONTRIBUTING.md](CONTRIBUTING.md)、
[SECURITY.md](SECURITY.md)。变更记录：[CHANGELOG.md](CHANGELOG.md)。

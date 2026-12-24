# 本项目 SolidWorks 接入记录

## 来源与范围

- 来源：<https://github.com/wzyn20051216/solidworks-automation-skill>
- 来源接入记录标注上游快照：`48f99dd7b20f072f3ae65285ba8d1c70516c6d97`，包版本`2.0.0`，另含下述本地接口修正。
- 使用范围：Record Companion项目，工作区为`<WORKSPACE>`；2026-10-09从只读硬件资料库完整复制465个文件、67个子目录，初始逐文件SHA-256一致。
- 本机安装位置：项目内`.agents/skills/solidworks-automation/`；保留上游MIT许可证、脚本、参考资料、子技能和本地接口修正。项目级快照随仓库交接，不安装到全局目录。
- 用户指定本机Python COM API路线，不配置、启动或注册MCP。源包附带MCP代码仅作为完整快照保留。本文件只在本机维护；可公开范围见工作区`references/project-setup.md`。

## 本机环境

- 软件：SOLIDWORKS Design Premium 2026 SP4.1，API 版本 `34.4.1`，简体中文界面。
- 可执行文件：`<SOLIDWORKS_EXECUTABLE>`。
- Python：`<PYTHON_EXECUTABLE>`，3.13.5；`pywin32`、`comtypes` 和 PyMuPDF 已可用。
- 模板：`<SOLIDWORKS_TEMPLATE_DIRECTORY>/`，可使用 `gb_part.prtdot`、`gb_assembly.asmdot`、`gb_a4.drwdot`。
- 使用 `scripts/sw_preflight.py` 检查当前状态；历史环境记录不能替代实时检查。
- 本轮临时脚本、测试零件及验证证据放在独立的`<TASK_TEMP_DIRECTORY>/solidworks-20261009-project-check/`；正式产品模型随`mechanical/`对应工程保存。

## 本地修正

1. `sw_part.shell()` 调用 `IModelDoc2.InsertFeatureShell()`，并回读新建 Shell 特征；该方法不属于 FeatureManager，原生返回值为 void。
2. 工程图 `add_view()` 在英文标准视图名未创建视图时使用本机中文名称；自适应标准视图创建复用该入口。
3. `sw_export.export_to_pdf()` 支持传入应用对象或附着现有实例，避免依赖文档中未暴露的 `GetSldWorksObject`。本机 `SetSheets(1, ...)` 返回 False；使用选项 `3` 和 BSTR 数组指定页名，导出全部页时先枚举完整页名列表。工程图子技能的 PDF 入口复用该函数。

## 验证证据与限制

2026-10-09本项目验证使用`<PYTHON_EXECUTABLE>`：

- `scripts/sw_preflight.py`通过；`scripts/cad_studio.py doctor`检测到Python 3.13.5、pywin32/comtypes及SOLIDWORKS 2026 SP4.1，必需环境错误数为0。DXF/OCCT/FEA等可选后端未就绪，不影响本轮原生零件与STL测试，未为它们额外安装依赖。
- 后端路由选择`solidworks-com-pywin32`，附着已打开的SOLIDWORKS实例，API版本`34.4.1`，没有另启实例。
- 独立测试圆柱直径40 mm、厚8 mm：草图完全定义且无Fix，拉伸得到一个实体；SLDPRT保存重开后草图消费关系和体积一致，体积约10,053.09649 mm³。
- STL导出成功，二进制文件含240个三角面；读取网格包络为40×40×8 mm。STL本身无单位，已用已知尺寸核对数值尺度。
- 自审查报告通过，等轴测、前/上/右视图已导出，等轴测预览已目视检查。测试仅关闭本轮创建/重开的零件；原有文档集合、未保存状态和活动文档均保留。

产物与复现脚本在上述独立临时目录：`project-smoke-cylinder.SLDPRT`、`project-smoke-cylinder.stl`、`verify_project_solidworks.py`、`verification.json`及`evidence/`。

来源技能在其他项目曾记录圆角、抽壳、工程图及PDF等测试，那些历史结果不作为本项目通过证据。本轮只验证连接、基础建模、原生保存与STL导出，不代表产品结构、装配、打印、完整制造图或高级功能已验收；保留的本地接口修正未在本轮逐项重测。

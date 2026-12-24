# L3 v0.2 原生SW研究交付

主装配：`record_companion_l3_integrated_complete.SLDASM`（53件）。
内部装配：`record_companion_l3_integrated_internal.SLDASM`；两套引用同一parts目录。

此版本从公开L3源生成53个真实实体，逐件导入为SLDPRT，再实际创建固定组件装配。
每件均保存重开核对实体数、体积和包络；两装配保存重开核对组件引用、固定状态与位姿。
证据见 `evidence/solidworks-verification.json`；各视角PNG与SW导出STEP/STL在当前目录。

主要改动：B版44×44×1.6毫米天线、45×32×1.6毫米核心板；可拆天线托盘、后抽读卡器托架、底部电池托架。
保留400×260×134毫米研究壳体与220毫米盘、8毫米轴。电池仅为未定占位。
这些SLDPRT含导入实体，并非完整SW草图参数特征树；尺寸源在公开的build_model.py/parameters.json。
原V3工程未修改。核心芯片高度、焊线、禁布区、紧固、真实取放/RF/声学/热与实物拆装均未验证。

完整工程已按D097收录，仍是未制造的研究。通过对应实物门槛后，再按项目发布规则整理结构模块。

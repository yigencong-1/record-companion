# 第二批首次导出失败

2026-10-10，初始实现0.2.0-batch2。控制台实际输出18个确定场景PASS、1个隔离场景UNRESOLVED、3个未执行层DEFERRED；导出traces.jsonl时发生`TypeError: Unsupported evidence value: set`，进程退出1，summary.md未生成。因此本目录不是完整验收包，不作最终通过证据。

根因：X08独立期望比较引用来源集合，运行器只支持dataclass/bytes，未支持set。修复将set排序后输出为数组。此前已输出results.json，部分traces.jsonl、真实DB/WAV/子进程任务及当时source/完整保留，不覆盖。

# 首次证据导出失败：2026-10-10

运行 `python -B run.py --output evidence/run-20261010-batch1`，控制器场景断言返回23 PASS、1 UNRESOLVED、6 DEFERRED，但进程退出1，证据包不完整，不以这次终端输出认定完整验收成功。

失败位置：`run.py` 在写 `traces.jsonl` 时调用 `json.dumps(record)`；其中一个断言含 `AudioToken` 对象。

```text
TypeError: Object of type AudioToken is not JSON serializable
```

根因：期望/实际断言可能保留dataclass或UID原始bytes，证据导出只支持普通JSON类型。修正为对dataclass递归转字段、bytes保留hex与长度；版本更新至0.1.1，重新运行生成完整证据。该问题只涉及PC证据导出，没有硬件运行或产品规则变更。

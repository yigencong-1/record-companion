# RC-08 第一批实际运行结果

实现：`0.1.1-batch1`；Python 3.13.5；共同基线 `5262430cb385316403daadc68f4142c04d6f2259`。

虚拟控制器证据；1000ms为可注入测试参数，不是实物保护阈值。

| 场景 | 实际状态 | 覆盖/未执行原因 |
|---|---|---|
| BOOT02 | FAIL | D052,D073;L19 |
| ADAPTER02 | FAIL | D072;adapter boundary |

计数：PASS=0，FAIL=2，UNRESOLVED=0，DEFERRED=0。

事件前后状态、命令/回调、断言期望/实际及失败栈见 `traces.jsonl`。
`UNRESOLVED`表示已执行隔离测试但产品选择仍待决定；`DEFERRED`未执行。
完整X01–X12、配置/引用/媒体修复、持久化、R2和硬件准入均未因本次运行宣称完成。

# RC-08 第一批实际运行结果

实现：`0.1.2-batch1`；Python 3.13.5；共同基线 `5262430cb385316403daadc68f4142c04d6f2259`。

虚拟控制器证据；1000ms为可注入测试参数，不是实物保护阈值。

| 场景 | 实际状态 | 覆盖/未执行原因 |
|---|---|---|
| X01 | PASS | D066,D067,D069;L01,L02 |
| X02 | PASS | D066,D075;L26,L29 |
| X03 | PASS | D067,D071,D079,D082;L08,L09,E02 |
| X04 | PASS | D052,D073;L19,L23 |
| X05 | PASS | D074;L13,L24 |
| X06 | PASS | D072;L18,L28 |
| L05 | PASS | D066;L04,L05 |
| L06 | PASS | D067;L06 |
| L27 | PASS | D071,D075;E03,C24-partial |
| L12 | PASS | D068,D079;L12,L20-partial |
| E01 | PASS | D079;L22,E01 |
| E15 | PASS | D082;E15 |
| L15 | PASS | D068;L15 |
| RACE01 | PASS | D068,D082 |
| RACE02 | PASS | D075,D082 |
| L13 | PASS | D074;L13 |
| L25 | PASS | D066,D074;L14,L25 |
| L10 | PASS | D068;L10 |
| D074-A | PASS | D074 |
| ADAPTER01 | PASS | D072;L07-domain-only,L16-suggestion |
| RACE03 | PASS | D068 |
| LOOP01 | PASS | D067 |
| IDENTITY01 | PASS | D069;RC-08A-02 |
| BOOT02 | PASS | D052,D073;L19 |
| ADAPTER02 | PASS | D072;adapter boundary |
| RC-08A-01 | UNRESOLVED | UNRESOLVED product behavior |
| X07 | DEFERRED | Second batch: configured binding/playlist commits and frozen active snapshots |
| X08 | DEFERRED | Second batch: track/playlist/active/startup references and deletion protection |
| X09 | DEFERRED | Second batch: runtime bad-track skip and validated media publication |
| X10 | DEFERRED | Second batch: all-bad STOP_ERROR and explicit PLAY after repair |
| X11 | DEFERRED | Second batch: last successful save, state notification order and persistence |
| X12 | DEFERRED | Second batch: lost reply/idempotency and durable commit/receipt recovery |

计数：PASS=25，FAIL=0，UNRESOLVED=1，DEFERRED=6。

事件前后状态、命令/回调、断言期望/实际及失败栈见 `traces.jsonl`。
`UNRESOLVED`表示已执行隔离测试但产品选择仍待决定；`DEFERRED`未执行。
完整X01–X12、配置/引用/媒体修复、持久化、R2和硬件准入均未因本次运行宣称完成。

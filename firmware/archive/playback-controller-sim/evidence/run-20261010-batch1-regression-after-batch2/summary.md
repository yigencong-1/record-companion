# RC-08 实际运行结果（batch=1）

实现：`0.2.1-batch2`；Python 3.13.5；共同基线 `5262430cb385316403daadc68f4142c04d6f2259`。

虚拟音频/NFC；持久化案例使用真实PC文件与独立进程中断/重启。1000ms仅为模拟参数。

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

计数：PASS=25，FAIL=0，UNRESOLVED=1，DEFERRED=0。

事件前后状态、命令/回调、断言期望/实际及失败栈见 `traces.jsonl`。
`UNRESOLVED`表示已执行隔离测试但产品选择仍待决定；`DEFERRED`未执行。
PC过程证据不等于SD物理掉电、音质、NFC或整机R2/硬件准入通过。

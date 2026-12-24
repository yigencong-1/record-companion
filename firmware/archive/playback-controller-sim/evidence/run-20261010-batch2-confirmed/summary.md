# RC-08 实际运行结果（batch=2）

实现：`0.2.2-batch2`；Python 3.13.5；共同基线 `5262430cb385316403daadc68f4142c04d6f2259`。

虚拟音频/NFC；持久化案例使用真实PC文件与独立进程中断/重启。1000ms仅为模拟参数。

| 场景 | 实际状态 | 覆盖/未执行原因 |
|---|---|---|
| X07 | PASS | D077,D078;C06,C07,E13 |
| SNAP-C | PASS | D071,D077,D078 |
| SNAP-A | PASS | D078;C02,C06 |
| X08 | PASS | D076,D083;C08,C09,E06 |
| REF-ACTIVE | PASS | D076,D077,D083;C23,E05 |
| REF-AUDIO | PASS | D076;C09 |
| REF-RACE | PASS | D076,D083,D085;E04,E21 |
| X09 | PASS | D080,D084;C21,E07,E16,E17 |
| MEDIA-OLD | PASS | D084;RC-08C-02 |
| MEDIA-FAIL | PASS | D084;C10,E12 |
| RUNTIME-OPEN | PASS | D074,D080 |
| X10 | PASS | D080,D084;C22,E08,E18 |
| X11 | PASS | D085;C05,E09,E19 |
| X12 | PASS | D085;C19,E10,E20 |
| PROC-TXN | PASS | D085;C20,RC-08C-01 |
| PROC-DUP | PASS | D085;RC-08C-01 |
| PROC-MEDIA | PASS | D084;C11,RC-08C-02 |
| PROC-BOOT | PASS | D052,D073 |
| PROC-PARTIAL | PASS | D084;C10,C11,E16 |
| RC-08B2-01 | PASS | User confirmed 2026-10-10;D080,D084 |
| RECOVERY-ORDER | PASS | User confirmed 2026-10-10;D077 |
| SD-POWER | DEFERRED | Physical SD/FAT power loss and ESP32 recovery require actual storage/electrical bench |
| REAL-ADAPTERS | DEFERRED | 03/04 real audio/NFC callbacks, thresholds, UI/HTTP and concurrency timing |
| CODEC-MP3 | DEFERRED | Real MP3 validation/decoding; PC publisher only validates synthetic PCM WAV |

计数：PASS=21，FAIL=0，UNRESOLVED=0，DEFERRED=3。

事件前后状态、命令/回调、断言期望/实际及失败栈见 `traces.jsonl`。
`UNRESOLVED`表示已执行隔离测试但产品选择仍待决定；`DEFERRED`未执行。
PC过程证据不等于SD物理掉电、音质、NFC或整机R2/硬件准入通过。

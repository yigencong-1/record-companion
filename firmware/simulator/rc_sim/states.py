"""音频状态与候选参数，供各模块共用。"""

STOPPED = "STOPPED"            # 普通停止（无会话或会话已清理）
PLAYING = "PLAYING"
STARTING = "STARTING"
PAUSED = "PAUSED"
STOPPED_USER = "STOPPED_USER"  # B/C 内 STOP_AUDIO：音频停、模式在、禁止自动循环（D075）
STOP_ERROR = "STOP_ERROR"      # B/C 内全部不可播：音频停、模式在（D080）

DEFAULT_FAULT_THRESHOLD_MS = 3000  # 候选参数，仅用于检验规则；真实阈值待实测（D072）

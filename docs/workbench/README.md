# ROG 本地仿真工作台

## 环境要求

- Python 3.13+
- Windows 10/11、Linux 或 macOS
- 项目依赖由 `pyproject.toml` 管理

## 安装与启动

在仓库根目录执行：

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# Linux/macOS
source .venv/bin/activate

python -m pip install -e ".[dev]"
rog-workbench
```

浏览器打开 http://127.0.0.1:8000 。服务默认只监听本机回环地址，不应在未经安全加固的情况下暴露到局域网或公网。

也可以使用：

```bash
python -m fog_simulation.workbench.cli
```

## 当前能力

- Playwright 浏览器冒烟验收覆盖设备结构选择、高亮、实时模式启动、完成、进度和动画状态；持续验收还检查暂停冻结仿真时间、继续恢复、停止不写入部分历史，并上传浏览器截图制品。

- 设备结构示意：光源、耦合器、相位调制器、光纤敏感环、光电探测器、驱动采集与解调处理单元；可选择设备查看功能。

- 浏览器配置角速度工况、仿真时长、噪声、滤波参数。
- 实时仿真模式通过 WebSocket 按完整调制周期增量计算并推送信号帧，驱动顺/逆时针光脉冲动画和实时遥测；支持启动、暂停、继续、停止及 0.5×～10×播放速度。
- 配置 Sagnac、干涉仪、相位调制和采样参数。
- 后端调用 ROG 原有 FOG Python 模块运行真实仿真。
- 展示输入角速度、干涉光强、含噪与滤波信号，以及周期解调角速度估计。
- 固定随机种子时可重复生成噪声样本。
- SQLite 持久化运行历史，支持历史任务列表与结果回放；默认只保留最近 50 次成功运行，可通过 `ROG_WORKBENCH_MAX_HISTORY_RUNS` 调整。
- 导出完整 JSON、原始多通道 CSV 和周期解调序列 CSV。
- 支持在页面配置 Sagnac、干涉仪、调制器和解调采样参数。

## 当前限制

- 当前解调器每个完整调制周期输出一个相位估计，并按 Sagnac 标度因数换算角速度序列。
- Allan 方差仅在至少 1000 个完整调制周期的连续角速度估计序列上计算；零偏不稳定性和角度随机游走仍需独立验证。
- 解调采用调制周期同步估计，使用干涉信号直流项与同步相关项构成 atan2 相位估计，并按离散采样波形校准。
- 干涉模型已应用耦合器可见度和光纤损耗。
- 当前默认角速度为 0.1 rad/s；无歧义 Sagnac 相位范围为 (-π, π)；超出时服务端拒绝结果，避免把混叠相位误报为真实输入。
- 当前指标仍属于仿真模型结果，不代表实物标定精度。
- 实时模式按完整调制周期分块计算：角速度/Sagnac 相位、调制、干涉、逐块噪声、带状态的因果 SOS 滤波和周期同步解调；每块完成后立即推送，不预先计算完整记录。
- 实时模式使用因果状态滤波，批量模式使用零相位 filtfilt；噪声按帧信号 RMS 生成。两种模式的差异会写入结果诊断信息，不能将两种结果当作完全相同的数值轨迹。
- 实时模式按仿真时间节奏发送数据帧；设备动画与数据帧同步，但不是硬件在环（HIL）、物理设备实时采集或实时操作系统保证。
- 工作台是本地仿真工具，不代表已完成硬件在环或实物标定。
- 单次仿真最多允许 200,000 个采样点，超限时服务端拒绝请求。
- 历史数据库默认保存在用户目录下的 `.rog_workbench/history.sqlite3`，可通过 `ROG_WORKBENCH_HOME` 指定工作目录。

## API

- `GET /api/health`
- `GET /api/defaults`
- `POST /api/simulations`
- `WS /ws/realtime`：首条消息发送仿真参数与播放速度；后续发送 `pause`、`resume`、`stop` 控制命令。

交互式 API 文档可在本地服务启动后访问 `/docs`。


## 浏览器验收

CI 的 `browser-smoke` job 在 Ubuntu + Chromium 中启动真实本地服务并执行浏览器交互，截图制品名为 `rog-workbench-browser-acceptance`。本地可选安装：

```bash
python -m pip install -e ".[browser]"
python -m playwright install chromium
python tests/browser_smoke.py
```

该自动化浏览器验收不替代 Windows 桌面真人走查。


## 实时性能测量

安装项目后，可从仓库根目录运行可重复的增量仿真计算基准：

```bash
python scripts/benchmark_workbench_realtime.py --duration 10 --frame-cycles 20 --playback-speed 1
```

报告包括帧计算耗时 P50/P95/最大值、计算实时倍率、样本吞吐率、仿真实际完整周期时长和 Python 跟踪分配峰值。该基准只测数值计算与 Python 跟踪分配，不包含 WebSocket 网络、浏览器绘图或操作系统完整进程 RSS。CI 会运行 0.2 秒短基准，便于在 Linux 与 Windows 上留存对照日志。


## 历史记录保留策略

- 默认保留最近 50 次成功仿真，超出后在写入新记录时自动清理最旧记录。
- 可通过环境变量 `ROG_WORKBENCH_MAX_HISTORY_RUNS` 调整保留数量；最小值为 1。
- 历史记录保留策略只限制本地 SQLite 的成功运行条数，不限制用户主动导出的 JSON/CSV 文件。

## 实时链路性能指标口径

- 计算耗时：当前数据帧的数值计算耗时。
- 服务端发送耗时：WebSocket `send_json` 调用耗时，包含服务端序列化/发送等待，不等同于单向网络延迟。
- 帧节奏偏差：服务端相邻帧发送起点间隔减去目标仿真帧墙钟时长。
- 浏览器帧处理耗时：浏览器收到 WebSocket 消息后，执行本帧 UI 更新与绘图的同步耗时。
- 这些指标分别观察计算、服务端发送节奏和浏览器处理，不构成严格的端到端单向网络时延测量。


## SQLite 并发与空间观测

- SQLite 使用 WAL journal、NORMAL synchronous 和 5 秒 busy timeout，降低历史读取与新记录写入之间的锁冲突。
- 历史面板展示保留记录数、数据库文件大小和 WAL 文件大小；`GET /api/history/stats` 提供详细存储统计。
- 最近 50 条记录策略控制逻辑记录数量，不等于数据库文件立即缩小；SQLite 可能保留已释放页面供后续复用。

## 实时仿真分块存储

- 实时 WebSocket 模式在每个数据帧计算完成后，将该帧信号独立压缩写入 SQLite 的 `run_chunks` 表；最终 `runs` 记录只保存输入、输出、指标和诊断摘要。
- `GET /api/simulations/{run_id}/chunks?start=0&limit=100` 可分页读取原始信号块；`limit` 最大 500。
- 历史详情接口为兼容旧工作台仍会按页重建完整信号数组，因此调用详情接口仍会产生与整条运行记录规模相当的瞬时内存占用。需要大规模回放/下载时应使用分块接口。
- 用户主动停止或未完成的实时运行会清理已写入的临时分块；只有完整运行才写入正式历史摘要。
- 实时增量模式不再在内存中累计高采样率的完整信号数组，仅保留小型的周期相位统计序列；批量模式仍保留完整数组响应。

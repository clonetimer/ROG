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


## 长时实时仿真与内存边界

- 实时模式允许最长 600 s 请求时长，采样点硬上限为 6,000,000；默认采样率 10 kHz 时，10 分钟正好达到上限。实际可运行时长还受设备 CPU、磁盘吞吐与可用空间约束。
- 实时分块模式不累计高采样率完整信号数组，也不累计全部周期相位数组；只保留常量级相位均值统计量，所有逐周期信号保存在 SQLite chunk 中。
- 长时结果的 Allan 方差当前标记为 unavailable；需要后续实现可验证的在线 Allan 统计器，不能为了节省内存而静默给出不完整结果。
- `/api/simulations/{run_id}/chunks` 是长时回放/下载的推荐入口；兼容历史详情 API 会重建完整数组，不适合超长记录。


## 异常中断恢复

- 实时运行开始写入首个 chunk 时，在 `run_sessions` 登记 `running` 会话。
- 正常完成后，正式历史摘要写入成功，同时会话状态改为 `completed`。
- 服务重启时，API startup recovery 会清理仍标记为 `running` 的会话及其 chunk，避免崩溃遗留孤儿分块。
- 用户主动停止时立即清理 chunk 和会话标记。
- 恢复策略采用“未完成运行不保留为成功历史”；不会尝试从中断点续算，因为随机数状态、滤波器状态和解调器状态尚未持久化为可恢复检查点。


## 分块历史回放与数据库完整性

- 历史列表点击实时仿真记录时，先读取轻量摘要 `/api/simulations/{run_id}/summary`，再通过 `/api/simulations/{run_id}/chunks` 每页最多 20 块地读取信号。
- 回放页面不再请求旧的完整详情 JSON；数据块按页传输，组装完成后交给现有曲线渲染器。当前浏览器仍会在回放结束后持有完整曲线数组，尚未实现视窗化/降采样绘图。
- `GET /api/history/integrity` 返回 SQLite `PRAGMA integrity_check`、外键检查、孤立 chunk 数和未完成会话数。
- 历史状态栏显示数据库完整性状态；该检查会扫描 SQLite 数据页，适合诊断/验收，不建议在每个高频帧上调用。


## 历史信号流式 CSV 导出

- 每条历史记录旁提供 CSV 导出链接：`GET /api/simulations/{run_id}/export.csv`。
- 对实时分块记录，服务端按 100 个 chunk 一页读取，逐页生成 CSV 文本块并交给 StreamingResponse，不在浏览器构造完整 CSV 字符串。
- 对旧版批量仿真记录，保留兼容导出；由于旧数据原本以完整数组存储，服务端需要先读取该历史数组，再逐行编码。
- CSV 导出字段包括时间、输入角速度、Sagnac 相位、调制相位、干涉光功率、噪声功率和滤波功率。
- 流式传输降低浏览器 CSV 字符串的额外内存峰值，但网络下载客户端仍会按浏览器下载管理器策略缓存/落盘。


## 按采样窗口读取历史

- 新增 `GET /api/simulations/{run_id}/window?start_sample=0&end_sample=10000`，只查询与半开采样区间重叠的 SQLite chunks，并裁剪首尾块。
- 单次窗口最多 2,000,000 个采样点；超出返回 422。
- 解调序列按每个调制周期一个值进行相应裁剪。
- 当前历史回放 UI 仍使用分页 chunk 完整加载；window API 已供后续时间轴/视窗控件使用，尚未接入交互式缩放拖动。

## 长时存储压力测试

使用独立数据目录运行，避免把压力测试记录写入日常工作区：

```powershell
$env:ROG_WORKBENCH_HOME = "$PWD/.rog-stress"
python scripts/stress_workbench_realtime.py --minutes 1
python scripts/stress_workbench_realtime.py --minutes 5
python scripts/stress_workbench_realtime.py --minutes 10
```

脚本会逐帧计算并写入 SQLite，输出样本数、chunk 数、运行耗时、tracemalloc 峰值、可选进程 RSS 和数据库/WAL 占用。若需要 RSS 指标，额外安装 `psutil`。这项测试会生成正式历史记录；建议使用独立数据目录。



## 长时压力测试

使用隔离的数据目录运行本地压力脚本：

```powershell
$env:ROG_WORKBENCH_HOME = "$PWD/.rog-stress"
python scripts/stress_workbench_realtime.py --minutes 1
python scripts/stress_workbench_realtime.py --minutes 5
python scripts/stress_workbench_realtime.py --minutes 10
```

脚本会逐帧计算并写入 SQLite，输出样本数、chunk 数、运行耗时、tracemalloc 峰值、可选进程 RSS 和数据库/WAL 占用。安装 `psutil` 后可采集进程 RSS。可设置 `ROG_STRESS_REPORT` 将结果另存为 JSON。脚本失败时会清理当前未完成运行的 chunk。该压力测试尚未在本轮自动执行，必须实际运行并保留报告后才可判定通过。


## 历史视窗交互

- 选择实时分块历史后，工作台显示起始/结束采样点输入框；默认先加载开头最多 10,000 个采样点。
- 修改采样区间后点击“加载当前窗口”，浏览器调用 `/api/simulations/{run_id}/window`，只取重叠的 SQLite chunks 并绘制该局部波形。
- 视窗请求最大 2,000,000 个原始采样点；窗口范围以半开区间 `[start_sample, end_sample)` 解释。
- 旧批量历史仍使用兼容详情回放，没有 chunk 窗口接口；CSV 导出继续走服务端导出链接。


## 秒级历史时间轴

- 历史实时记录的窗口输入改为仿真时间（秒），按记录中的 `sampling_rate_hz` 转换成半开采样区间后请求 window API。
- 增加可拖动时间窗口起点滑块，以及 1 秒、5 秒和全局视图快捷操作；窗口跨度保持不变时可平移。
- 时间输入支持亚毫秒精度，避免高采样率数据只能按毫秒粒度选择。
- 首次打开历史记录仍只加载最多 10,000 个采样点；用户可以修改秒级起止时间重新读取。
- 当前视窗仍受 2,000,000 个采样点上限约束；全局视图超过上限时只取从起点开始的最大允许窗口，并非自动加载整段。


## 波形图拖动选取历史时间窗口

- 历史实时记录的输入角速度 Canvas 支持鼠标/触控指针横向拖动，拖动起止位置按当前可见时间范围换算为秒。
- 松开指针后自动更新起止时间并请求局部窗口；拖动距离过短时不触发读取。
- 该交互只在已选中实时分块历史时启用；批量历史仍使用兼容详情视图。
- “最大可读窗口”明确表示从当前记录起点读取单次 API 允许的最大窗口，不承诺覆盖超过 2,000,000 采样点的整条长记录。


## 历史波形滚轮缩放与复位

- 在输入角速度历史波形上滚轮向上缩小时间跨度（放大局部），滚轮向下扩大时间跨度（缩小视图），缩放锚点跟随鼠标横向位置。
- 双击波形恢复从记录起点开始的最大可读窗口（最多 2,000,000 个采样点），不会对更长记录承诺一次性全局加载。
- Playwright 覆盖拖动选区后滚轮缩放、双击复位，并验证样本数按预期缩小/恢复。
- 大窗口拖动使用首尾时间样本定位，不再对整个时间数组展开 Math.min/Math.max，避免大数组参数展开导致浏览器 RangeError。


## 统一秒级时间轴与曲线坐标

- 三张历史曲线增加横轴秒数刻度（5 个刻度点），统一采用当前视窗的时间边界。
- 输入角速度和三路光功率曲线共用高频采样时间范围；解调角速度曲线使用逐调制周期的 `demodulation_time_s`，但显示相同物理时间坐标。
- 实时曲线保留最近 5,000 个样本，同时维护对应仿真时间数组；输入/光功率图和解调图分别使用采样时间与解调周期时间作为横轴。
- Playwright 检查输入角速度和光功率 Canvas 的起止时间范围一致，防止不同曲线横轴归一化后出现时间错位。

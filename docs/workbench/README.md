# ROG 本地仿真工作台

## 环境要求

- Python 3.13+
- Windows 10/11、Linux 或 macOS
- 项目依赖由 `pyproject.toml` 管理

## 安装与启动

### Windows 一键启动（推荐）

在仓库根目录使用 PowerShell：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\\scripts\\start_workbench_windows.ps1
```

脚本会检查 Python 3.13+、创建项目虚拟环境、安装依赖、启动本地服务并打开浏览器。默认地址为 http://127.0.0.1:8000。停止服务：

```powershell
.\\scripts\\stop_workbench_windows.ps1
```

可指定其他本地端口，例如 `.\\scripts\\start_workbench_windows.ps1 -Port 8765`。首次启动会创建虚拟环境并安装依赖，后续启动直接复用；更新仓库代码后，如依赖有变化，可执行 `.\\scripts\\start_workbench_windows.ps1 -Update` 更新安装。数据保存在 `%LOCALAPPDATA%\\ROG\\workbench`，日志也保存在该目录。

### 手动启动（Windows / Linux / macOS）

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# Linux/macOS
source .venv/bin/activate

python -m pip install -e .
rog-workbench
```

也可以使用 `python -m fog_simulation.workbench.cli` 启动。环境变量 `ROG_WORKBENCH_PORT` 可配置端口，默认 8000；服务始终绑定 `127.0.0.1`，不应在未经安全加固的情况下暴露到局域网或公网。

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

脚本会逐帧计算并写入 SQLite，输出样本数、chunk 数、运行耗时、tracemalloc 峰值、可选进程 RSS 和数据库/WAL 占用。安装 `psutil` 后可采集进程 RSS。可设置 `ROG_STRESS_REPORT` 将结果另存为 JSON。脚本失败时会清理当前未完成运行的 chunk。2026-12-02 的 GitHub Actions 已实际完成 1/5/10 分钟三档隔离压力运行，报告制品及实测数据见 `ROG_WORKBENCH_R1_PLAN.md` 的“长时存储压力验证结果”章节。该测试覆盖增量计算与 SQLite 存储，不等同于 WebSocket/browser 端到端实时播放测试。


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


## 波形物理量标注与图例

- 输入角速度和解调角速度图明确标注纵轴单位 `rad/s`，横轴为仿真时间 `s`。
- 干涉光功率图明确标注纵轴单位 `W`，并以固定颜色图例区分干涉光功率、含噪光功率和滤波光功率。
- Playwright 检查三个图表的物理单位，以及光功率三条曲线的名称均可见。


## 波形纵轴刻度与光功率曲线显隐

- 三张 Canvas 曲线图分别根据当前可见信号自动计算 Y 轴范围，不共用不同物理量的量程。
- Y 轴显示 5 个数值刻度；小量级/大量级数值使用科学计数法，其余使用有效数字格式。
- 光功率图的干涉光功率、含噪光功率和滤波光功率提供独立复选框；关闭某条曲线后，Y 轴自动按剩余可见曲线重新缩放。
- 显隐开关同时作用于历史回放和实时曲线。
- Playwright 检查默认勾选状态及三条曲线显隐控件可交互。


## Y 轴手动量程与自动量程

- 三张曲线图分别提供自动量程开关、Y 最小值、Y 最大值和应用按钮；不同图表互不共享量程。
- 自动量程按当前可见信号计算 Y 范围；光功率图排除已关闭曲线后重新计算。
- 手动量程要求最小值/最大值均为有限数，且最大值严格大于最小值；未输入有效范围时保持自动量程绘制，避免空白图表。
- 手动量程同时应用于实时和历史绘图；重新开启自动量程恢复数据驱动范围。
- Playwright 验证光功率图手动设置 [0, 0.01] 后 Canvas 使用指定边界，再切回自动量程。


## 手动 Y 轴量程与浏览器拖动测试稳定性

- 三张图独立支持自动/手动 Y 轴范围；手动范围需为有限数且 max > min。
- 手动输入无效或尚未完成时，绘图继续采用自动量程，不清空当前曲线；点击应用时校验范围。
- 历史波形拖动事件增加状态标记（started/loading/too-short/no-history），便于诊断浏览器交互。
- 自动化测试对 pointer 事件使用确定性事件分发，单独验证事件处理与窗口读取逻辑；真实鼠标操作仍由浏览器手工验收补充。


## 波形窗口局部统计

- 输入角速度、解调角速度和当前可见光功率曲线分别显示样本数、最小值、最大值、算术均值和 RMS。
- 统计范围严格对应当前已加载的历史时间窗口；实时模式统计当前滚动缓存（最近 5,000 个高频采样点及其解调周期样本）。
- 光功率统计遵循曲线显隐状态，隐藏曲线不显示统计行。
- RMS 按 `sqrt(mean(x²))` 计算；非有限数据点不参与统计，空序列显示无有效数据。
- 浏览器回归测试验证统计字段和 `[3, 4]` 的 min/max/mean/RMS 计算结果。


## 当前波形窗口统计 CSV 导出

- 新增“导出当前窗口统计 CSV”按钮，导出当前已加载窗口的统计摘要，而非整条历史记录。
- CSV 列为 signal、unit、sample_count、min、max、mean、rms；包含输入角速度、解调角速度及当前可见的光功率曲线。
- 光功率曲线显隐状态影响统计导出内容；导出文件使用 UTF-8 BOM 和 CRLF，便于桌面表格软件识别。
- Playwright 验证浏览器下载触发、文件扩展名、编码读取及关键统计字段。


## 双工况时间对齐与解调精度对比

- 历史记录面板允许选择两个不同的实时仿真记录进行比较。
- 每个工况先读取轻量摘要，再读取最多 2,000,000 个采样点的历史窗口；比较区间取两条记录输入采样时间和解调周期时间的共同交集。
- 两组解调角速度按真实 `demodulation_time_s` 时间戳线性插值到共同时间网格，不按数组下标直接比较；共同网格最多 5,000 点。
- 对比图显示 A/B 两组解调角速度；统计区分别报告估计角速度 RMS 与相对各自输入真值的误差 RMS（rad/s）。
- 本对比适用于相同物理定义、单位和模型配置的工况；不同设备参数或调制/采样配置差异应在报告中注明，当前工具不自动做跨模型校准。
- Playwright 使用两次不同输入角速度的实时仿真，验证历史选项、共同时间对齐和误差 RMS 输出。


## CSV 转义规则修复

- 统计 CSV 字段仅在包含逗号、双引号或 CR/LF 换行符时加引号；普通字母（包括 n）不触发转义。
- 双引号按 CSV 规范重复转义；文件仍使用 UTF-8 BOM 和 CRLF 行结束符。
- 浏览器验收逐列解析并核对 `signal, unit, sample_count, min, max, mean, rms` 表头，避免依赖格式化子串。


## 双工况滤波效果与对比报告

- 双工况比较在共同仿真时间网格上对齐两组解调角速度，报告估计角速度 RMS 和相对各自输入角速度真值的误差 RMS。
- 同一窗口内分别将含噪光功率、滤波光功率与理想干涉光功率比较，计算滤波前/后的功率残差 RMS。
- 同时报告信号 RMS 与残差 RMS 之比形成的 SNR 指标及改善量（dB）。该值是基于当前仿真信号定义的比较指标，不替代独立仪器测量的物理 SNR 标定；因果滤波延迟也会计入残差。
- 对比报告 CSV 包含共同时间范围、比较点数、对齐方法、两工况的角速度估计 RMS/误差 RMS、滤波前后功率残差 RMS 和 SNR 改善量。
- Playwright 验证两工况比较输出滤波指标，并下载检查 CSV 报告字段。


## 双工况实验条件可追溯性

- 双工况比较摘要同时显示每组输入噪声水平与随机种子。
- 对比 CSV 增加输入角速度、noise_level、random_seed 和 sampling_rate_hz，使结果可以追溯到对应实验条件。
- 浏览器测试将第二组工况设为 noise_level=0.25、random_seed=20261202，并检查界面与导出文件均保留这些条件。
- 这只是两组工况的直接比较入口；完整噪声水平扫描（多级 noise_level 批量执行、重复随机种子统计、均值/置信区间）尚未实现，不将双工况比较等同于噪声敏感性完整实验。


## 多噪声水平批量敏感性实验

新增 `scripts/noise_sweep_workbench.py`，使用批量仿真服务执行可复现的噪声水平扫描。默认噪声水平为 `0,0.1,0.25,0.5,1.0`，每个水平使用 5 个固定随机种子 `11,23,37,51,79`；输入角速度、时长、截止频率和 FOGConfig 在同一批次中保持不变。

运行示例：

```powershell
python scripts/noise_sweep_workbench.py --duration 0.1 --omega 0.05
```

可调整扫描条件：

```powershell
python scripts/noise_sweep_workbench.py --noise-levels 0,0.05,0.1,0.2,0.4 --seeds 11,23,37,51,79 --duration 0.1 --omega 0.05 --output artifacts/rog-noise-sweep
```

输出：
- `noise-sweep-replicates.csv`：每次重复的噪声水平、随机种子、输入条件、角速度误差 RMS、滤波前后光功率残差 RMS、SNR 改善量。
- `noise-sweep-summary.csv`：按噪声水平汇总的均值和标准差。
- `noise-sweep-report.json`：完整实验条件、逐次结果和汇总结果。

该扫描调用批量仿真服务，使用零相位滤波；实时流使用因果 SOS 滤波且噪声按帧生成。因此批量扫描用于噪声敏感性分析，不应直接宣称与实时模式数值等价。当前脚本为离线实验工具，不自动创建工作台历史记录。


## CI 中执行噪声敏感性实验

Ubuntu 工作流在单元测试和短时实时 benchmark 后，执行默认 5 个噪声水平 × 5 个固定随机种子的 25 次批量实验，并上传 `rog-noise-sensitivity-report` 制品。制品包括逐次 CSV、分组汇总 CSV 和 JSON 完整报告。Windows 工作流继续执行跨平台单测，不重复执行该批量实验。

CI 实验固定时长 0.1 s、输入角速度 0.05 rad/s、FOGConfig 默认参数和滤波截止频率；此结果是自动化环境下的可复现实验样本，不等同于 Windows 桌面实机性能或实时 WebSocket 路径评测。


## CI 源码交付包

PR 验证通过后，CI 的 `source-package` job 会生成不含 Git 元数据的源码 ZIP，并同时提供 SHA-256 校验文件。下载后先在 PowerShell 中校验：

```powershell
Get-FileHash .\\ROG-workbench-R1-source.zip -Algorithm SHA256
Get-Content .\\ROG-workbench-R1-source.zip.sha256
```

两处 SHA-256 值应一致。解压后进入项目根目录，执行 Windows 一键启动脚本：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\\scripts\\start_workbench_windows.ps1
```

首次启动安装依赖；后续启动复用虚拟环境。若项目依赖定义发生变化，执行 `-Update`。CI 源码包仅在测试、浏览器验收和长时压力任务全部成功后生成；源码包不是独立 EXE 安装程序，目标电脑仍需 Python 3.13+ 和网络依赖安装能力。

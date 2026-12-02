# ROG 简版可视化仿真工作台 R1

## 目标

在不重写 FOG 物理/信号算法、不改变现有命令行入口的前提下，为 ROG 增加本地浏览器工作台。用户能够配置工况、运行真实仿真、查看信号链和性能指标、回看历史任务并导出数据。

## 范围与非目标

### R1 范围
- 本地 Web 工作台，默认仅监听 loopback 地址。
- 参数表单与服务端校验，显示单位、默认值、范围依据和物理含义。
- 调用 ROG 原生 Python 模块执行仿真，不复制算法、不伪造结果。
- 结构化结果契约：参数快照、运行元数据、时间轴、输入/中间/输出信号、指标、警告和错误。
- 任务状态、历史记录、结果回放、CSV/JSON 导出。
- Windows / Linux 本地启动说明与自动化测试。

### R1 非目标
- 不开发在线云平台、用户账号或远程多用户服务。
- 不增加智能体、三维光学场景、硬件实时采集或硬件闭环。
- 不在缺乏物理依据时增加新的噪声模型、故障模型或性能指标。
- 不把单次解调标量或 Monte Carlo 重复试验误当成连续时间序列来计算 Allan 方差。

## 当前仓库审计基线

依据当前 main 的 README、main.py、FOGConfig、ErrorAnalyzer、Interferometer、Demodulator 和 simulation_guide：

1. 核心模块已存在：Sagnac、Interferometer、PhaseModulator、Demodulator、SignalProcessor、ErrorAnalyzer、Plotter。
2. 当前主入口是 main.py 的命令行流程；仓库尚未检索到 FastAPI、Flask 或 Streamlit 工作台。
3. main.py 的 run_fog_simulation() 只返回少量标量指标，没有向调用方返回完整时间序列和中间信号，不能直接满足工作台展示。
4. 保存 JSON 时引用了未在函数内定义的 angular_velocity 变量；应使用明确的输入工况元数据，修复后增加回归测试。
5. 初始 main.py 将 10 次独立噪声重复运行得到的 demodulated_phase 标量列表传给 Allan 方差等指标，已在 R1 分支修正：独立重复试验仅用于重复性统计，周期解调序列才可用于连续稳定性分析。
6. ErrorAnalyzer.calculate_allan_variance() 的输入语义是等间隔角速度序列；工作台现在每个完整调制周期输出一个估计，并在至少 1000 个周期时计算 Allan 方差。
7. README 与 simulation_guide 对默认 duration / angular_velocity / noise_level 的描述不一致；以实际 FOGConfig 为程序默认事实，并统一文档。
8. 现有 README 标注 Python 3.13+，pyproject.toml 也要求 >=3.13；R1 不擅自降低版本要求。

## 产品信息架构

首页入口：
- 开始仿真
- 历史记录
- 查看结果
- 仿真帮助

仿真配置分组：
- 输入工况：角速度模式（constant/sine）、幅值、频率、时长。
- Sagnac：波长、光纤长度、线圈面积、匝数。
- 干涉仪：输入光功率、耦合比、损耗。
- 相位调制：调制频率、调制幅度、波形类型。
- 解调与采样：解调频率、采样率。
- 信号质量：噪声水平。

结果分区：
- 输入角速度与 Sagnac 相位差。
- 调制相位与干涉光强。
- 原始/含噪/滤波信号。
- 解调结果与参考输入对比（仅当定义和维度匹配时）。
- Allan deviation/variance（仅在有效连续等间隔角速度序列可用时展示）。
- 指标卡、警告、参数快照和导出。

## 架构决策

- Web：轻量 HTML/CSS/JavaScript，图表使用 ECharts。
- API：FastAPI；任务执行与 HTTP 路由分离。
- 仿真适配层：新增统一 Python service，调用现有 fog_simulation 模块。
- 数据模型：Pydantic 请求/响应模型；numpy 数组在 API 边界显式序列化。
- 任务存储：R1 先采用本地 SQLite 或可替换的轻量存储；结果文件置于用户指定工作目录，路径必须限制在该目录内。
- 安全：默认绑定 127.0.0.1；不开放任意文件路径读写；限制时长、采样率和总采样点数；不允许前端提交任意 Python 代码。

## 结构化结果契约（R1）

每次运行至少记录：
- run_id、created_at、status、elapsed_seconds、engine_version。
- config：完整且不可变的参数快照。
- input：time_s、angular_velocity_rad_s。
- signals：sagnac_phase_rad、modulated_phase_rad、interference_power_w、noisy_power_w、filtered_power_w。
- output：demodulated_phase_rad（明确标注为单次估计还是序列，不混淆维度）。
- metrics：数值、单位、算法定义、validity。
- diagnostics：warnings、errors、sampling_rate_hz、sample_count。

不支持或不可信的指标应返回 unavailable + 原因，禁止以 0 或伪造曲线代替。

## 分阶段执行与验收

### P0：内核适配与可信结果契约
- 审计核心模块输入输出与数值维度。
- 抽离可复用的仿真服务接口，保留 main.py CLI 兼容。
- 修复保存结果中的工况变量错误。
- 为连续信号、重复试验和指标计算明确不同数据结构。
- 增加服务层单元测试、端到端回归测试和数值/维度断言。

验收：真实仿真可通过 Python API 调用；返回完整信号序列；JSON 可序列化；CLI 原有参数仍可用；不再把重复试验标量作为 Allan 输入。

### P1：工作台 MVP
- 首页四入口与参数配置页。
- 表单参数解释、边界校验、预设工况。
- 真实仿真任务启动、状态查询和错误反馈。

验收：浏览器配置一次仿真，后端确实调用 ROG 内核，结果与 CLI/服务层一致。

### P2：结果与历史
- 信号链曲线、指标卡、警告与参数快照。
- 历史任务、回放、参数对比。
- JSON/CSV/PNG 导出。

验收：刷新页面后历史任务仍可查询；导出数据与页面展示一致。

### P3：产品化与综合验收
- Windows / Linux 启动脚本与依赖安装说明。
- 自动化 API/UI 测试、异常参数测试、资源限制测试。
- 可用性走查：非程序员从首页完成配置、运行、读图和导出。

验收：干净环境按文档启动；测试通过；无模拟数据冒充真实仿真；main 未被直接修改，最终通过 PR 交付。

## 工作约束

- 所有开发在 feature/rog-workbench-r1 及其后续分支进行，不直接提交 main。
- 每一阶段先有可验证的测试，再进入下一阶段。
- 不为赶 UI 进度绕过物理量纲、采样语义和数值正确性审查。
- 任何指标若定义、输入数据或量纲未确认，界面必须明确标注“暂不可用/待验证”。


## R1 迭代记录（2026-12-01）

### 已实现
- 统一 Python 仿真服务、FastAPI 本地接口、浏览器工作台。
- 参数表单覆盖输入工况、Sagnac、干涉仪、调制器与采样配置。
- SQLite 历史记录、结果回放、JSON/CSV 导出。
- 调制器方波在半周期边界采用确定性分段，避免浮点 sin(pi) 导致不平衡采样。
- 新增每调制周期一次的同步解调；使用实际离散采样波形的 DC 与同步相关项构造 atan2 估计。
- 相位估计经 Sagnac scale factor 转换为角速度序列；输入相位超出 (-pi, pi) 时拒绝，避免静态相位混叠。
- 干涉仪模型接入耦合器可见度与光纤损耗；解调标定同步补偿可见度与损耗。
- 对周期解调后的角速度序列增加 Allan 方差计算门槛（至少 1000 个周期）；bias instability 与 ARW 仍保持 unavailable，直到完成标准系数/斜率拟合和单位核验。
- CLI 已切换到周期同步解调，独立重复试验不再冒充 Allan 输入。
- 修复 setuptools 多顶层包发现导致的 editable install 失败；补充 CI 回归。

### 已知限制
- 当前干涉信号是简化两臂干涉模型；未建模偏振、相干长度、背向散射、调制器动态响应、光源 RIN、探测器带宽/散粒噪声等效应。
- 相位唯一范围仍受单通道干涉模型限制；高角速度常值工况超过 ±pi 时必须拒绝，不能仅靠静态测量解包裹。
- Allan 方差以每调制周期一个估计为采样序列；其统计意义仍需用更长时长、噪声谱对照和参考实现进一步验证。
- Windows 实机启动、真人浏览器走查仍未完成。


## 设备可视化与实时仿真模式增量（2026-12-01）

### 用户提出的产品要求
- 增加可识别的设备结构图示与设备功能入口。
- 增加实时仿真模式；运行时设备应有与仿真状态关联的动画。
- 交互组织参考 SatAgentSimulation 简版工作台：设备/主场景、设备单元说明、模式切换、实时状态与主要操作分层。

### 已实现的候选能力
- 浏览器内新增 FOG 光路结构 SVG：光源、耦合器、相位调制器、光纤敏感环、光电探测器、驱动采集、解调处理单元。
- 设备清单可点击，展示各部件职责并高亮对应结构。
- 光纤敏感环有顺时针/逆时针双向光脉冲动画；实时状态控制 SVG 动画暂停/继续。
- WebSocket `/ws/realtime` 以仿真时间节奏流式发送数据帧；设备流程节点按进度高亮，实时更新输入角速度、解调角速度、相位、进度与曲线。
- 提供启动、暂停、继续、停止和 0.5×～10×播放速度。
- 实时模式复用相同 FOG 数值内核，完整计算后按仿真时间分帧播放；明确不是 HIL 或物理设备实时采集。
- 停止会话不将未完成结果写入历史；完成的会话进入 SQLite 历史库。
- Windows CLI 中文帮助编码问题已针对 UTF-8 输出修复。

### 验收边界
- 当前设备图为结构/光路示意，不是机械 CAD、实物三维模型或装配尺寸图。
- 实时模式是本地软件仿真数据流播放，动画与帧进度同步，不代表实时操作系统时限保证或硬件闭环。
- 仍需 Linux/Windows CI 全绿、浏览器端实际走查（桌面与窄屏）、暂停/恢复/停止交互验证和设备动画截图验收。


## 增量实时仿真实现记录（2026-12-01）

### 从“预计算后播放”改为“计算一帧、推送一帧”
- 新增 `fog_simulation/workbench/streaming.py`，按完整调制周期组织增量计算。
- 默认每帧 20 个调制周期；在 1 kHz 调制频率下约为 20 ms 仿真时间。
- 每个数据帧只计算当前时间片的输入角速度、Sagnac 相位、调制相位、干涉光强、噪声、滤波和周期同步解调，随后立即 yield 给 WebSocket；不再先构造整段批量结果再切片。
- 低通滤波改用 SOS 因果滤波并跨帧传递滤波状态；批量模式仍保留零相位 filtfilt。两者的滤波相位响应不同，结果元数据显式记录。
- 实时噪声按当前帧的光强 RMS 生成；批量模式按整段信号 RMS 生成。结果元数据显式记录噪声生成方式。
- 实时帧按完整调制周期对齐；不足一个完整周期的尾部采样不发出，最终结果记录实际执行时长和请求时长。
- 运行中浏览器曲线保留最近 5000 个样本，避免每帧重绘时只显示单个数据块。
- 暂停/继续状态以服务端确认消息为准，避免 UI 先显示暂停但后台仍在完成当前数据帧的竞态。
- WebSocket 断开时取消接收命令任务；停止的未完成任务不写入历史。

### 验收新增
- 服务层测试验证首帧可在完整仿真结束前独立产出、帧边界周期对齐、全部帧拼接长度和最终角速度序列。
- API 测试验证 WebSocket 声明 `incremental_cycle_aligned`，并返回因果滤波执行元数据。
- 浏览器测试验证实时曲线累计完整数据帧，而不是每帧重置。
- 本轮最新代码 CI 正在执行；未取得最终全绿前不登记通过。

### 语义限制
- 这是分块数值仿真，不是物理硬件 HIL。
- 因实时因果滤波与批量零相位滤波的差异，实时与批量的滤波曲线不能要求逐点完全相等；对比应检查输入、相位、无噪声恢复和滤波器各自定义。


## 实时帧性能计时与播放节奏校正（2026-12-01）

- 每个增量帧新增 `compute_time_ms`、`simulated_frame_time_ms`、`compute_realtime_factor`。
- `compute_realtime_factor = 仿真帧时长 / 本帧计算耗时`；大于 1 表示单帧计算本身快于对应仿真时长，小于 1 表示计算阶段无法单独跟上目标实时节奏。
- WebSocket 播放等待时间改为 `max(0, 目标墙钟帧时长 - 本帧计算耗时)`，避免计算完成后再额外等待完整帧时长造成播放速度偏慢。
- 工作台实时遥测显示计算倍率与帧计算耗时；该值不包含网络传输、浏览器绘图和调度延迟，不能单独视为端到端实时因子。
- 新增服务层和 WebSocket 测试断言，确保计时字段随帧返回。


## 可重复性能基准增量（2026-12-01）
- 新增 `scripts/benchmark_workbench_realtime.py`，支持设置仿真时长、每帧调制周期数和目标播放速度。
- 报告帧计算耗时 P50/P95/最大值、计算实时倍率均值/最小值、样本吞吐率、实际完整周期仿真时长和 Python tracemalloc 峰值。
- CI 在 Linux 与 Windows 测试后执行 0.2 秒短基准，形成可对照的 Actions 日志。
- 基准明确不包含 WebSocket 网络传输、浏览器绘图、操作系统完整进程 RSS；不得把计算倍率误称为端到端实时性能。


## 历史保留与端到端链路计时（2026-12-01）

### 历史记录资源上限
- SQLite 成功运行记录默认保留最近 50 条；新增成功记录时按创建时间清理更旧记录。
- 可通过 `ROG_WORKBENCH_MAX_HISTORY_RUNS` 配置，非法配置回退默认值 50，最小保留值 1。
- 新增回归测试验证超过保留上限后只保留最新记录。

### 实时链路计时
- 每帧保留数值计算耗时与计算实时倍率。
- WebSocket 层新增上一帧发送耗时、相邻帧发送起点间隔、目标间隔和节奏偏差。
- 完成消息汇总服务端发送耗时均值/最大值、节奏偏差均值/最大绝对值及帧数。
- 浏览器测量收到帧消息后的同步 UI 更新与绘图耗时。
- Playwright 检查服务端发送/节奏偏差与浏览器处理指标在实时面板可见。
- 指标不宣称测得单向网络延迟或严格端到端实时性；服务端发送耗时含 JSON 序列化与发送等待，浏览器处理耗时不包含后续屏幕合成与显示器刷新。


## CI 实测结果（2026-12-01，0.2 s / 10,000 samples / 20 cycles per frame）

| 指标 | Ubuntu Python 3.13 | Windows Python 3.13 |
|---|---:|---:|
| 单帧计算耗时 P50 | 9.04 ms | 8.51 ms |
| 单帧计算耗时 P95 | 9.30 ms | 13.26 ms |
| 单帧计算耗时最大值 | 9.30 ms | 13.26 ms |
| 计算实时倍率均值 | 2.22× | 2.26× |
| 计算实时倍率最小值 | 2.15× | 1.51× |
| 样本吞吐率 | 14,263 samples/s | 14,500 samples/s |
| Python tracemalloc 峰值 | 0.575 MB | 0.575 MB |

说明：
- 这是 CI runner 上的短时计算基准，不代表用户目标机器或端到端播放性能。
- tracemalloc 仅统计 Python 跟踪分配，不是进程 RSS。
- 两个平台的最小计算实时倍率均大于 1；但 Windows P95 接近 20 ms 帧预算，仍需长时、不同负载与浏览器端测量。
- 本轮 Linux、Windows 各 76 项测试通过；Playwright Chromium 设备/实时交互验收通过并上传截图制品。


## 实时分块持久化与长时运行边界（2026-12-01）

- 实时 WebSocket 运行每个完整调制周期帧独立压缩写入 SQLite `run_chunks`，不再累计高采样率信号数组。
- 分块编号由绝对起始采样点和固定帧长度确定，避免最后一帧不足固定长度时发生索引冲突。
- 实时模式仅用常量级累计量计算平均解调相位；逐周期数据由 chunk API 提供。
- 新增 chunk 分页读取和历史重建测试，覆盖多帧跨页读取。
- 实时接口允许最长 600 s 请求时长，采样点硬上限提高到 6,000,000；默认 10 kHz 下覆盖 10 分钟。磁盘、CPU 和实时延迟仍受实际设备约束。
- 长时 chunk 模式的 Allan 方差暂不可用；在线 Allan 统计器须另行实现并验证，不能在不保存足够统计状态时伪报指标。
- 历史详情兼容接口会重建完整数组；长记录使用分页 chunk API。


## 历史回放与绘图内存优化增量（2026-12-01）
- 历史回放使用轻量 summary API + chunk API 分页读取，避免服务端详情接口一次性解压整条运行结果。
- 新增 SQLite 完整性诊断 API：`PRAGMA integrity_check`、外键检查、孤立 chunk 和未完成 session 计数。
- 浏览器绘图新增 extrema-preserving min/max downsampling：按画布宽度限制绘图点数，保留每个桶的局部最小/最大值及时间顺序。
- Playwright 增加 100,000 点压力向量测试，要求降采样结果不超过 1,200 点且保留人工注入峰值。
- 限制说明：分页读取完成后浏览器仍保留完整原始数组用于导出/数据交互；降采样仅限制 Canvas 绘制点数，不是浏览器原始数据内存上限。下一阶段可将回放升级为按视窗请求 chunk 和流式 CSV 导出。


## 流式历史 CSV 导出（2026-12-01）
- 新增 `GET /api/simulations/{run_id}/export.csv`，实时分块记录由服务端按 100 个 chunk 一页读取并逐页生成 CSV 响应。
- 历史列表每条记录旁提供直接 CSV 下载链接。
- 保持旧版批量仿真历史兼容；旧记录没有独立 chunk，需要从原有完整数组编码导出。
- CSV 包含时间、输入角速度、Sagnac 相位、调制相位、干涉光功率、噪声功率和滤波功率。
- API 测试覆盖多 chunk 行顺序和旧批量记录兼容；Playwright 覆盖浏览器下载触发。
- 流式 CSV 避免浏览器构造完整 CSV 文本，但旧批量历史服务端仍需加载原有完整数组；网络下载本身由浏览器下载管理器接管。


## 采样窗口查询与长时压力脚本（2026-12-02）
- 新增 `/api/simulations/{run_id}/window`，按半开采样区间检索重叠 chunk 并裁剪首尾块；单次最多 2,000,000 个采样点，负起点、空区间和超限请求拒绝。
- 新增窗口边界、跨 chunk 裁剪和最大窗口限制 API 测试。
- 新增 `scripts/stress_workbench_realtime.py`，支持 1/5/10 分钟，按帧增量计算并写入 SQLite，报告采样数、chunk 数、耗时、tracemalloc、可选 RSS、DB/WAL 大小。
- 压力脚本异常退出时清理当前 run 的未完成 chunk；可通过 `ROG_STRESS_REPORT` 保存 JSON 报告。
- 额外 GitHub 手动压力工作流因未产生可执行 job，已撤销该 workflow 文件；压力脚本保留为本地可运行工具，不把未执行的 1/5/10 分钟测试记为通过。
- 当前窗口 API 尚未接入历史页面时间轴，历史 UI 仍按分页加载完整记录；浏览器端仍持有完整数组。


## 长时存储压力验证结果（2026-12-02）

CI run `46890482711` 在隔离的 Ubuntu runner 工作目录完成 1/5/10 分钟存储压力验证；同一 run 的 Ubuntu/Windows 单测和 Chromium 浏览器验收均通过（91 passed per OS，browser-smoke success）。

| 指标 | 1 分钟 | 5 分钟 | 10 分钟 |
|---|---:|---:|---:|
| 采样点 | 600,000 | 3,000,000 | 6,000,000 |
| 分块数 | 3,000 | 15,000 | 30,000 |
| 计算+存储耗时 | 37.29 s | 291.15 s | 486.07 s |
| samples / wall second | 16,091 | 10,304 | 12,344 |
| tracemalloc 峰值 | 0.631 MiB | 1.292 MiB | 1.286 MiB |
| 进程 RSS 前→后 | 未采集 | 140.55→145.01 MiB | 141.74→144.04 MiB |
| SQLite 数据库 | 15.60 MiB | 75.46 MiB | 149.70 MiB |
| 结束时 WAL | 0 B | 0 B | 0 B |

所有压力任务均验证实际采样点数等于预期值、进度为 1.0、SQLite 历史记录保存一条且存储采样计数一致。1/5/10 分钟分别上传独立报告制品。

边界：上述测试是增量计算+SQLite 写入，不是节奏播放的 WebSocket/浏览器端到端压力测试；RSS 仅为运行前后快照，不是期间峰值。10 分钟任务耗时约 486 秒，平均处理吞吐约 12.3k samples/s，适用于离线仿真/加速计算评估，不构成 10 kHz 墙钟实时保证。

同一 CI run 中 Linux/Windows 均 91 项测试通过，Chromium 浏览器 smoke 通过。SQLite 写入失败、并发历史保留与实时异常清理测试包含在测试套件内。真实磁盘耗尽、断电/进程强杀和用户 Windows 桌面真人验收仍需单独执行。


## 最新异常恢复 CI 与十分钟复测（2026-12-02）

提交 `123ed5c3` 修正异常恢复测试的会话生命周期：SQLite 触发器在第二帧写入时执行 ABORT，测试验证 WebSocket 返回错误、未完成 chunk/session 被清理；解除触发器后通过 `append_run_chunk` + `save_run` 完成一条正式历史记录，再执行数据库完整性检查。测试不降低 orphan chunk 检查标准。

CI run `46900481847`：Ubuntu 92 passed、Windows 92 passed、Chromium browser-smoke success；5 分钟与 10 分钟压力任务均成功。最新 10 分钟实测：6,000,000 samples、30,000 chunks、604.17 s 计算+SQLite、9,931 samples/s、tracemalloc peak 1.269 MiB、RSS 140.52→144.78 MiB、SQLite 157,028,352 bytes（约 149.73 MiB）、结束 WAL 0 B。报告检查确认 expected/actual/stored sample count 一致、progress=1.0、history run_count=1。

重要解释：本轮 10 分钟仿真处理耗时略高于 600 s 请求时长，故吞吐率略低于 10 kHz。该压力脚本验证数据生成与 SQLite 存储完整性，不验证 WebSocket 节奏播放能在墙钟 600 s 内完成；不能宣称 10 kHz 实时性能。5 分钟复测为 3,000,000 samples、15,000 chunks、289.23 s、10,372 samples/s、RSS 140.52→144.88 MiB、DB 79,130,624 bytes、WAL 0 B。

制品：5 分钟 `15615608627`，10 分钟 `15617060257`，浏览器截图 `15615249629`。当前 10 分钟结果比前次 run（486.07 s）慢，说明 CI runner/系统负载存在波动；应保留重复测量，不据单次差异推断代码性能退化。

剩余边界：真实磁盘耗尽、断电/进程强杀恢复和 Windows 桌面真人验收仍未完成。

## Windows 首次启动与真实 CLI 冒烟验收增量（2026-12-02）

- CLI 新增 `ROG_WORKBENCH_PORT` 配置，默认 8000；无论端口如何配置，仍固定绑定 `127.0.0.1`，不开放任意网络接口。
- 新增 `scripts/smoke_workbench_startup.py`：通过当前 Python 解释器启动真实 CLI 子进程，使用隔离临时历史目录与动态空闲端口，检查 `/api/health` 和首页 HTML，并确保测试结束关闭子进程。
- Ubuntu/Windows 测试矩阵在 pytest 后增加 CLI 启动 smoke，验证打包安装后的命令入口不只是 TestClient 内部调用可用。
- 新增 Windows PowerShell 一键启动与停止脚本：检查 Python 3.13+、创建 `.venv`、安装项目、以隐藏进程启动服务、健康检查后打开浏览器；停止脚本校验 PID 对应的命令行，避免误杀无关进程。数据与日志默认放在 `%LOCALAPPDATA%\\ROG\\workbench`。
- 新增 CLI 单元测试覆盖默认端口、可配置端口及非法端口。
- Windows 桌面真人验收仍未由 CI 代替；PowerShell 脚本需在实际 Windows 桌面环境执行确认。

- Windows 启动脚本增加 `-NoBrowser`，供无桌面 CI 环境进行真实启动/健康检查；Windows CI 增加 PowerShell AST 语法解析检查，防止启动/停止脚本语法错误进入交付分支。


## CLI 安装启动 CI 结果与 Windows 启停实测自动化（2026-12-02）

CI run `46908534442` 全部通过：Ubuntu 97 passed、Windows 97 passed；两平台真实 CLI 子进程启动 smoke 均通过；Windows PowerShell 启停脚本 AST 解析通过；Chromium browser-smoke、5 分钟和 10 分钟压力任务通过。

该 CI 的 10 分钟压力运行：6,000,000 samples、30,000 chunks、336.40 s 计算+SQLite、17,836 samples/s、tracemalloc peak 1.289 MiB、RSS 141.63→144.05 MiB、DB 157,044,736 bytes、WAL 0 B。此吞吐高于上一轮 9,931 samples/s，表明 CI runner 负载/性能波动显著；不得以两次结果的差异推断单纯代码优化。仍是离线计算+SQLite压力测试，不等同于 WebSocket/browser paced E2E。

本轮进一步新增 `scripts/smoke_workbench_windows_launcher.ps1`，在 Windows CI 中调用实际启动脚本（`-NoBrowser`），分配动态本地端口，检查 PID 文件和 `/api/health`，再调用停止脚本并确认进程退出及 PID 文件清理。Windows CI 将执行该完整启停链路，而不只做 PowerShell AST 语法解析。提交 `80042df1`、`0d8430ea`；该新增启停流程等待下一轮 CI 结果。


## Windows 启停链路验收与源码交付包（2026-12-02）

CI run `46912054855` 全部通过：Ubuntu 97 passed、Windows 97 passed；两平台真实 CLI 子进程启动与 HTTP health/homepage smoke 通过；Windows PowerShell AST 语法检查通过；Windows 一键启动脚本实际启动服务、健康检查并由停止脚本终止进程的生命周期 smoke 通过；Chromium browser-smoke、5/10 分钟 SQLite 压力任务均通过。

本轮 10 分钟压力结果：6,000,000 samples、30,000 chunks、586.08 s 计算+SQLite、10,237 samples/s、tracemalloc peak 1.302 MiB、RSS 140.59→145.11 MiB、数据库 157,028,352 bytes、WAL 0 B。该次吞吐刚好略高于 10 kHz 样本速率；这仅是隔离计算+SQLite 脚本的平均处理吞吐，不代表 WebSocket/browser paced end-to-end 或在任意用户硬件上保证实时。

新增 `source-package` CI job：只有 Ubuntu/Windows tests、browser-smoke、5/10 分钟压力任务全部成功后，才通过 `git archive` 生成不含 `.git` 元数据的 R1 源码 ZIP，并上传 SHA-256 校验文件。文档说明校验方式、Windows 启动步骤和 Python 3.13+ 前置条件。源码 ZIP 不是 EXE 安装程序；此 job 新增后仍待下一轮 CI 验证。

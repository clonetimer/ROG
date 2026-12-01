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

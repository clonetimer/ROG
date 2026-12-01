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

- 浏览器配置角速度工况、仿真时长、噪声、滤波参数。
- 配置 Sagnac、干涉仪、相位调制和采样参数。
- 后端调用 ROG 原有 FOG Python 模块运行真实仿真。
- 展示输入角速度、干涉光强、含噪与滤波信号，以及周期解调角速度估计。
- 固定随机种子时可重复生成噪声样本。
- SQLite 持久化运行历史，支持历史任务列表与结果回放。
- 导出完整 JSON、原始多通道 CSV 和周期解调序列 CSV。
- 支持在页面配置 Sagnac、干涉仪、调制器和解调采样参数。

## 当前限制

- 当前解调器每个完整调制周期输出一个相位估计，并按 Sagnac 标度因数换算角速度序列。
- Allan 方差仅在至少 1000 个完整调制周期的连续角速度估计序列上计算；零偏不稳定性和角度随机游走仍需独立验证。
- 解调采用调制周期同步估计，使用干涉信号直流项与同步相关项构成 atan2 相位估计，并按离散采样波形校准。
- 干涉模型已应用耦合器可见度和光纤损耗。
- 当前默认角速度为 0.1 rad/s；无歧义 Sagnac 相位范围为 (-π, π)；超出时服务端拒绝结果，避免把混叠相位误报为真实输入。
- 当前指标仍属于仿真模型结果，不代表实物标定精度。
- 工作台是本地仿真工具，不代表已完成硬件在环或实物标定。
- 单次仿真最多允许 200,000 个采样点，超限时服务端拒绝请求。
- 历史数据库默认保存在用户目录下的 `.rog_workbench/history.sqlite3`，可通过 `ROG_WORKBENCH_HOME` 指定工作目录。

## API

- `GET /api/health`
- `GET /api/defaults`
- `POST /api/simulations`

交互式 API 文档可在本地服务启动后访问 `/docs`。

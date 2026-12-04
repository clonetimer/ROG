# ROG - 光纤陀螺（FOG）仿真系统

## 1. 项目概述与主要功能特点

### 1.1 项目概述

ROG（Fiber Optic Gyroscope Simulation）是一个基于Python的光纤陀螺（FOG）仿真平台，采用模块化设计，实现了基于物理原理的FOG完整工作过程模拟。系统包括核心算法模块、参数配置模块、数据处理模块和可视化模块，支持参数化设置和结果可视化。

### 1.2 主要功能

- **核心算法仿真**：实现Sagnac效应计算、干涉仪模型、相位调制与解调算法
- **参数化配置**：支持通过配置文件或代码直接配置FOG仿真参数
- **信号处理**：实现噪声添加、滤波、信号放大等信号处理功能
- **误差分析**：提供Allan方差分析、零漂计算、标度因数误差分析等功能
- **结果可视化**：支持时间域信号图、频谱图、Allan方差图等多种可视化方式
- **完整测试套件**：包含单元测试、集成测试、精度测试、边界条件测试和性能测试

### 1.3 主要特点

- **模块化设计**：采用清晰的模块化架构，易于扩展和维护
- **基于物理原理**：严格按照FOG工作原理进行仿真，结果准确可靠
- **参数可配置**：支持灵活的参数配置，适应不同型号FOG的仿真需求
- **可视化支持**：提供丰富的可视化功能，便于结果分析和展示
- **全面的测试**：包含完整的测试套件，确保系统的准确性和稳定性
- **详细的文档**：提供完整的使用说明和技术文档

## 2. 环境要求与详细的安装步骤

### 2.1 环境要求

- **Python版本**：Python 3.13+
- **操作系统**：Windows 10/11, Linux, macOS
- **主要依赖库**：
  - numpy：数值计算
  - scipy：科学计算与信号处理
  - matplotlib：数据可视化
  - pytest：测试框架（可选，用于运行测试）

### 2.2 安装步骤

#### 2.2.1 克隆或下载项目

```bash
git clone <项目仓库地址>
cd ROG
```

#### 2.2.2 安装依赖

可以使用pip直接安装项目依赖：

```bash
pip install numpy scipy matplotlib pytest pytest-html
```

或者使用项目的pyproject.toml文件（如果有）：

```bash
pip install -e .
```

## 3. 本地开发环境配置指南

### 3.1 创建虚拟环境

建议使用虚拟环境来隔离项目依赖：

#### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

#### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3.2 安装开发依赖

在虚拟环境中安装项目依赖：

```bash
pip install numpy scipy matplotlib pytest pytest-html
```

### 3.3 配置编辑器

推荐使用以下编辑器进行开发：
- Visual Studio Code
- PyCharm
- Sublime Text

确保编辑器配置了正确的Python解释器（虚拟环境中的解释器）。

## 4. 项目启动与运行方法

### 4.1 开发模式

#### 4.1.1 直接运行Python脚本

可以直接运行Python脚本来启动仿真，支持多种命令行参数：

```bash
python main.py
```

**命令行参数说明：**

- `--config`：配置文件路径，用于加载自定义配置
- `--duration`：仿真时长（秒），覆盖配置文件中的设置
- `--angular_velocity`：角速度（rad/s），覆盖配置文件中的设置
- `--output_dir`：输出目录，用于保存仿真结果和日志
- `--visualize`：可视化结果，生成各种图表
- `--save_data`：保存仿真数据到JSON文件
- `--help`：显示帮助信息

**使用示例：**

```bash
# 基本仿真
python main.py --duration 1.0 --angular_velocity 1.0

# 使用配置文件
python main.py --config config.json --output_dir results

# 启用可视化和数据保存
python main.py --duration 2.0 --angular_velocity 0.5 --visualize --save_data

# 查看帮助信息
python main.py --help
```

#### 4.1.2 交互式开发

可以使用Python交互式环境进行开发和测试：

```bash
python
>>> from fog_simulation import Sagnac, Interferometer, FOGConfig
>>> config = FOGConfig()
>>> sagnac = Sagnac(**config.sagnac_params)
>>> sagnac.calculate_phase_difference(1.0)
```

### 4.2 生产模式

对于生产环境，可以将仿真系统集成到其他应用中，或者创建独立的可执行文件。

### 4.3 仿真结果解读

仿真运行后，会生成以下输出：

- **日志信息**：包含仿真参数、Sagnac相位差、解调相位差、零偏、零偏不稳定性、角度随机游走等信息
- **可视化图表**（当使用`--visualize`参数时）：
  - 原始干涉信号图
  - 带有噪声的干涉信号图
  - 滤波后的干涉信号图
  - Allan方差图
  - 误差统计图
- **仿真数据文件**（当使用`--save_data`参数时）：包含完整的仿真结果和配置信息

**关键结果指标：**

- **Sagnac相位差**：根据角速度计算得到的理论相位差
- **解调相位差**：通过解调算法从干涉信号中提取的相位差
- **零偏**：输出信号的平均值，反映陀螺仪的静态误差
- **零偏不稳定性**：Allan方差最小值，反映陀螺仪的短期稳定性
- **角度随机游走**：反映陀螺仪的随机噪声水平

这些指标可以用于评估FOG的性能和精度，以及不同参数配置对FOG性能的影响。

## 5. 单元测试、集成测试的具体执行命令与测试策略

### 5.1 测试框架

项目使用pytest作为测试框架，支持单元测试、集成测试、精度测试、边界条件测试和性能测试。

### 5.2 执行测试命令

#### 5.2.1 运行所有测试

```bash
python -m pytest tests/ -v
```

#### 5.2.2 运行特定测试文件

```bash
python -m pytest tests/test_sagnac.py -v
```

#### 5.2.3 运行特定测试用例

```bash
python -m pytest tests/test_sagnac.py::TestSagnac::test_calculate_phase_difference -v
```

#### 5.2.4 生成HTML测试报告

```bash
python -m pytest tests/ -v --html=test_report.html --self-contained-html
```

### 5.3 测试策略

项目采用分层测试策略：

- **单元测试**：测试各个模块的基本功能，如Sagnac效应计算、干涉仪模型等
- **集成测试**：测试模块之间的协同工作，如完整仿真流程
- **精度测试**：对比仿真结果与理论值的偏差，验证仿真精度
- **边界条件测试**：测试极端参数配置下的系统稳定性
- **性能测试**：评估系统的计算效率和资源占用情况

## 6. 目录结构说明

```
ROG/
├── docs/                    # 文档目录
│   ├── fog_principle.md     # 光纤陀螺机理知识文档
│   ├── simulation_guide.md  # 仿真使用说明文档
│   └── test_record.md       # 测试记录文档
├── fog_simulation/          # 仿真模块
│   ├── core/                # 核心算法模块
│   │   ├── __init__.py
│   │   ├── sagnac.py        # Sagnac效应计算
│   │   ├── interferometer.py # 干涉仪模型
│   │   └── modulation.py    # 相位调制解调
│   ├── config/              # 参数配置模块
│   │   ├── __init__.py
│   │   └── config.py        # 仿真参数配置
│   ├── data_processing/     # 数据处理模块
│   │   ├── __init__.py
│   │   ├── error_analysis.py # 误差分析
│   │   └── signal_processing.py # 信号处理
│   └── visualization/       # 可视化模块
│       ├── __init__.py
│       └── plot.py          # 结果可视化
├── tests/                   # 测试脚本目录
│   ├── __init__.py
│   ├── test_sagnac.py       # Sagnac效应测试
│   ├── test_interferometer.py # 干涉仪测试
│   ├── test_modulation.py   # 调制解调测试
│   ├── test_accuracy.py     # 精度测试
│   ├── test_boundary.py     # 边界条件测试
│   ├── test_integration.py  # 集成测试
│   └── test_performance.py  # 性能测试
├── main.py                  # 主程序入口
├── pyproject.toml           # 项目配置
├── .python-version          # Python版本配置
└── .gitignore               # Git忽略文件
```

### 6.1 目录功能说明

- **docs/**：存放项目文档，包括机理知识、使用说明和测试记录
- **fog_simulation/**：仿真系统的核心代码，包含各个功能模块
- **tests/**：测试脚本，包含单元测试、集成测试、精度测试等
- **main.py**：项目的主程序入口，用于启动仿真
- **pyproject.toml**：项目配置文件，包含项目信息和依赖配置
- **.python-version**：指定项目使用的Python版本
- **.gitignore**：Git忽略文件配置

## 7. 常见问题排查与解决方案

### 7.1 问题：运行测试时提示找不到fog_simulation模块

**解决方案**：使用`python -m pytest`命令运行测试，而不是直接使用`pytest`命令，这样会将当前目录加入Python路径。

```bash
# 错误方式
pytest tests/

# 正确方式
python -m pytest tests/
```

### 7.2 问题：主程序测试失败，提示No module named 'numpy'

**原因**：测试用例中使用`subprocess.run(["python", "main.py", ...])`时，默认使用系统全局Python解释器，而非虚拟环境中的解释器。

**解决方案**：在测试用例中使用`sys.executable`代替`"python"`，确保使用与运行测试相同的Python解释器。

```python
# 错误方式
result = subprocess.run(["python", "main.py", "--help"])

# 正确方式
import sys
result = subprocess.run([sys.executable, "main.py", "--help"])
```

### 7.3 问题：仿真过程中出现'list' object has no attribute 'reshape'

**原因**：`error_analysis.py`中的`calculate_allan_variance`方法尝试对Python列表调用`reshape`方法，而`reshape`是numpy数组的方法。

**解决方案**：在处理前将输入信号转换为numpy数组。

```python
# 修复前
signal[:num_blocks * m].reshape(num_blocks, m)

# 修复后
signal_array = np.array(signal)
signal_array[:num_blocks * m].reshape(num_blocks, m)
```

### 7.4 问题：可视化图表中中文显示乱码

**解决方案**：
1. 确保系统已安装中文字体
2. 调整matplotlib的字体设置

```python
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
```

### 7.5 问题：仿真速度慢

**解决方案**：
1. 减少仿真时长
2. 降低采样率
3. 优化代码，使用更高效的算法
4. 考虑使用并行计算

### 7.6 问题：仿真结果与理论值偏差大

**解决方案**：
1. 检查参数配置是否正确
2. 调整解调算法参数
3. 增加仿真时长，减少随机误差影响
4. 检查干涉信号生成和处理过程

### 7.7 问题：安装依赖时出现版本冲突

**解决方案**：
1. 使用虚拟环境隔离项目依赖
2. 指定依赖库的版本
3. 升级pip到最新版本

```bash
pip install --upgrade pip
```

### 7.8 问题：运行时提示缺少依赖库

**解决方案**：
1. 确保已安装所有必要的依赖库
2. 检查依赖库的版本是否符合要求
3. 使用pip安装缺少的依赖库

```bash
pip install <缺少的依赖库>
```

## 8. 项目文档与资源

- **光纤陀螺机理知识**：`docs/fog_principle.md`
- **仿真使用说明**：`docs/simulation_guide.md`
- **测试记录文档**：`docs/test_record.md`
- **测试报告**：运行测试后生成的`test_report.html`

## 9. 贡献指南

欢迎对项目进行贡献！如果您有任何建议或改进，请：
1. 提交Issue，描述问题或建议
2. Fork项目，进行修改
3. 提交Pull Request，说明修改内容

## 10. 许可证

[MIT License](LICENSE)

## 11. 联系方式

如有任何问题或建议，请联系项目维护者。

---

**ROG - 光纤陀螺（FOG）仿真系统**

*版本：v0.1.0*
*更新日期：2025-12-18*

### 归档和相位解调

启用 `--save_data` 后，JSON 同时保存实际运行参数和逐样本输入角速度、参考相位及干涉功率。方波相位调制只能从功率差还原相位正弦，解调值采用 ±π/2 内的主值。正弦相位调制用两路参考拟合相位。单个解调值对应整段信号的等效相位估计。

### 交互式分窗解调

安装 `requirements.txt` 中的依赖，然后执行 `python -m fog_simulation.workbench.server` 并打开 `http://127.0.0.1:8766/`。工作台先计算默认阶跃工况，可展开「仿真参数」改为正弦、恒速或其他窗口和调制设置。游标联动角速度、相位和当前窗的带噪干涉功率，手机宽度下可切换曲线。下载的 JSON 保存实际配置、全部光学采样和每个完整窗。

估计值标在窗口中心，窗口结束后才有足够样本输出估计。窗内参考超过解调主值范围时，工作台用仿真已知的参考相位标记歧义。

工作台按光纤长度和衰减计算检测光功率，以同一接收功率上限校准解调。对称光路中，1 km 光纤增加 10 dB/km 衰减会把检测光功率降至十分之一。噪声比例按接收光功率的样本标准差施加，可用相同种子重现。

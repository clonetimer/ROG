# 光纤陀螺（FOG）仿真使用说明

## 1. 仿真系统概述

本仿真系统是一个基于Python的光纤陀螺（FOG）仿真平台，采用模块化设计，实现了基于物理原理的FOG完整工作过程模拟。系统包括核心算法模块、参数配置模块、数据处理模块和可视化模块，支持参数化设置和结果可视化。

## 2. 系统架构与模块说明

### 2.1 系统架构

仿真系统采用模块化设计，主要包括以下模块：

- **核心算法模块**：实现Sagnac效应计算、干涉仪模型、相位调制与解调算法
- **参数配置模块**：管理FOG仿真的所有参数，支持配置文件加载
- **数据处理模块**：实现信号处理和误差分析功能
- **可视化模块**：提供仿真结果的可视化功能

### 2.2 模块说明

#### 2.2.1 核心算法模块

- **Sagnac**：计算旋转角速度引起的相位差
- **Interferometer**：将相位差转换为可检测的光强变化
- **PhaseModulator**：对光信号进行相位调制，提高检测灵敏度
- **Demodulator**：从调制后的信号中提取Sagnac相位差

#### 2.2.2 参数配置模块

- **FOGConfig**：管理FOG仿真的所有参数，支持从文件加载和保存配置

#### 2.2.3 数据处理模块

- **SignalProcessor**：处理FOG仿真中的信号，包括噪声添加、滤波、信号放大等
- **ErrorAnalyzer**：分析FOG仿真结果的误差，包括Allan方差分析、零漂计算等

#### 2.2.4 可视化模块

- **Plotter**：实现FOG仿真结果的可视化，包括时间域信号图、频谱图、Allan方差图等

## 3. 安装与环境配置

### 3.1 环境要求

- Python 3.13+
- 主要依赖库：
  - numpy：数值计算
  - scipy：科学计算与信号处理
  - matplotlib：数据可视化
  - pytest：测试框架（可选，用于运行测试）

### 3.2 安装方法

1. 克隆或下载项目代码
2. 创建虚拟环境（可选）：
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   .venv\Scripts\activate  # Windows
   ```
3. 安装依赖：
   ```bash
   pip install numpy scipy matplotlib pytest pytest-html
   ```

## 4. 仿真参数配置

### 4.1 参数配置方式

仿真系统支持两种参数配置方式：

1. **代码中直接配置**：通过修改FOGConfig对象的属性进行配置
2. **配置文件加载**：通过JSON文件加载配置

### 4.2 主要参数说明

#### 4.2.1 Sagnac效应参数

- **wavelength**：光波长，单位：m，默认：1550e-9
- **fiber_length**：光纤长度，单位：m，默认：1000
- **coil_area**：线圈面积，单位：m²，默认：0.1
- **num_turns**：线圈匝数，默认：1000

#### 4.2.2 干涉仪参数

- **input_power**：输入光功率，单位：W，默认：1e-3
- **coupling_ratio**：耦合器分光比，默认：0.5
- **loss**：光纤损耗，单位：dB/km，默认：0.2

#### 4.2.3 相位调制器参数

- **modulation_frequency**：调制频率，单位：Hz，默认：1000
- **modulation_amplitude**：调制幅度，单位：rad，默认：1.0 rad（R1 双通道同步解调默认值）
- **modulation_type**：调制类型，可选：'square'或'sine'，默认：'square'

#### 4.2.4 解调器参数

- **modulation_frequency**：调制频率，单位：Hz，默认：1000
- **sampling_rate**：采样率，单位：Hz，默认：10000

#### 4.2.5 仿真参数

- **duration**：仿真时长，单位：s，默认：0.01
- **angular_velocity**：角速度，单位：rad/s，默认：0.1
- **noise_level**：噪声水平，默认：0.1

### 4.3 配置文件格式

配置文件采用JSON格式，示例如下：

```json
{
    "sagnac_params": {
        "wavelength": 1550e-9,
        "fiber_length": 1000,
        "coil_area": 0.1,
        "num_turns": 1000
    },
    "interferometer_params": {
        "input_power": 1e-3,
        "coupling_ratio": 0.5,
        "loss": 0.2
    },
    "modulator_params": {
        "modulation_frequency": 1000,
        "modulation_amplitude": 1.5708,
        "modulation_type": "square"
    },
    "demodulator_params": {
        "modulation_frequency": 1000,
        "sampling_rate": 10000
    },
    "simulation_params": {
        "duration": 1.0,
        "angular_velocity": 1.0,
        "noise_level": 0.01
    }
}
```

## 5. 仿真运行步骤

### 5.1 基本使用示例

```python
from fog_simulation import (
    Sagnac, Interferometer, PhaseModulator, Demodulator,
    FOGConfig, SignalProcessor, ErrorAnalyzer, Plotter
)
import numpy as np

# 1. 初始化配置
config = FOGConfig()

# 2. 初始化各模块
sagnac = Sagnac(**config.sagnac_params)
interferometer = Interferometer(**config.interferometer_params)
modulator = PhaseModulator(**config.modulator_params)
demodulator = Demodulator(**config.demodulator_params)
signal_processor = SignalProcessor(sampling_rate=config.demodulator_params['sampling_rate'])
error_analyzer = ErrorAnalyzer(sampling_rate=config.demodulator_params['sampling_rate'])
plotter = Plotter()

# 3. 仿真参数
duration = config.simulation_params['duration']
sampling_rate = config.demodulator_params['sampling_rate']
time = np.arange(0, duration, 1/sampling_rate)
angular_velocity = config.simulation_params['angular_velocity']

# 4. 运行仿真
# 4.1 计算Sagnac相位差
sagnac_phase = sagnac.calculate_phase_difference(angular_velocity)

# 4.2 应用相位调制
modulated_phase = modulator.apply_modulation(sagnac_phase, time)

# 4.3 生成干涉信号
time, interference_signal = interferometer.generate_interference_signal(
    modulated_phase, 
    modulator.modulation_frequency, 
    duration, 
    sampling_rate
)

# 4.4 信号处理
noisy_signal = signal_processor.add_noise(interference_signal, config.simulation_params['noise_level'])

# 4.5 解调信号
demodulated_phase = demodulator.demodulate(noisy_signal, time)

# 5. 结果分析与可视化
# 5.1 绘制干涉信号
plotter.plot_time_domain(time, interference_signal, title='干涉信号', ylabel='光强 (W)')

# 5.2 绘制带有噪声的信号
plotter.plot_time_domain(time, noisy_signal, title='带有噪声的干涉信号', ylabel='光强 (W)')
```

### 5.2 从配置文件加载参数

```python
from fog_simulation import FOGConfig

# 加载配置文件
config = FOGConfig()
config.load_from_file('config.json')

# 使用加载的配置初始化模块
sagnac = Sagnac(**config.sagnac_params)
# ... 其他模块初始化 ...
```

## 6. 可视化功能使用

### 6.1 时间域信号图

```python
# 绘制单信号
plotter.plot_time_domain(time, signal, title='时间域信号', xlabel='时间 (s)', ylabel='幅值')

# 绘制多信号
plotter.plot_multiple_signals(time, [signal1, signal2], title='多信号对比', signal_names=['信号1', '信号2'])
```

### 6.2 频谱图

```python
# 计算频谱
frequencies, spectrum = signal_processor.fft_analysis(signal)

# 绘制频谱图
plotter.plot_spectrum(frequencies, spectrum, title='信号频谱', xlabel='频率 (Hz)', ylabel='幅值')
```

### 6.3 Allan方差图

```python
# 计算Allan方差
tau, allan_var = error_analyzer.calculate_allan_variance(angular_velocity_sequence)

# 绘制Allan方差图
plotter.plot_allan_variance(tau, allan_var, title='Allan方差图')
```

### 6.4 误差分析图

```python
# 绘制误差对比图
plotter.plot_error_comparison(measured_signal, reference_signal, time, title='误差对比图')

# 绘制误差直方图
errors = measured_signal - reference_signal
plotter.plot_error_histogram(errors, title='误差直方图')

# 绘制误差统计条形图
error_stats = error_analyzer.calculate_error_statistics(measured_signal, reference_signal)
plotter.plot_error_stats(error_stats, title='误差统计')
```

## 7. 误差分析功能

### 7.1 零偏与零偏不稳定性

```python
# 计算零偏
bias = error_analyzer.calculate_bias(signal)

# 计算零偏不稳定性
bias_instability, tau = error_analyzer.calculate_bias_instability(signal)
```

### 7.2 Allan方差分析

```python
# 计算Allan方差
tau, allan_var = error_analyzer.calculate_allan_variance(signal)

# 计算角度随机游走
angular_random_walk = error_analyzer.calculate_angular_random_walk(signal)
```

### 7.3 标度因数误差

```python
# 计算标度因数误差
scale_factor_error = error_analyzer.calculate_scale_factor_error(measured_signal, reference_signal)
```

### 7.4 误差统计

```python
# 计算完整的误差统计信息
error_stats = error_analyzer.calculate_error_statistics(measured_signal, reference_signal)
```

## 8. 仿真结果保存

### 8.1 配置保存

```python
# 保存配置到文件
config.save_to_file('config.json')
```

### 8.2 数据保存

```python
import numpy as np

# 保存信号数据到CSV文件
np.savetxt('signal_data.csv', np.column_stack((time, signal)), delimiter=',', header='Time,Signal')
```

### 8.3 图表保存

```python
# 绘制并保存图表
plotter.plot_time_domain(time, signal, title='时间域信号', save_path='time_domain.png')
```

## 9. 高级功能

### 9.1 批量仿真

```python
# 批量仿真不同角速度下的结果
angular_velocities = [0.1, 0.5, 1.0, 2.0, 5.0]
results = []

for omega in angular_velocities:
    # 运行仿真
    sagnac_phase = sagnac.calculate_phase_difference(omega)
    # ... 其他仿真步骤 ...
    results.append(demodulated_phase)

# 分析结果
# ...
```

### 9.2 自定义参数配置

```python
# 自定义参数配置
config.update_sagnac_params(wavelength=1310e-9, fiber_length=2000)
config.update_modulator_params(modulation_frequency=2000)
```

## 10. 常见问题与解决方案

### 10.1 仿真速度慢

**问题**：大规模仿真时，仿真速度较慢

**解决方案**：
- 减少仿真时长
- 降低采样率
- 优化代码，使用更高效的算法

### 10.2 仿真结果与理论值偏差大

**问题**：仿真结果与理论值存在较大偏差

**解决方案**：
- 检查参数配置是否正确
- 调整解调算法参数
- 增加仿真时长，减少随机误差影响

### 10.3 可视化图表中文显示问题

**问题**：可视化图表中中文显示乱码

**解决方案**：
- 确保系统已安装中文字体
- 调整matplotlib的字体设置

## 11. 扩展与二次开发

### 11.1 模块扩展

系统采用模块化设计，支持模块扩展：

- 可以扩展核心算法模块，实现更复杂的物理模型
- 可以扩展数据处理模块，添加新的信号处理算法
- 可以扩展可视化模块，添加新的可视化方式

### 11.2 自定义解调算法

```python
from fog_simulation.core.modulation import Demodulator

class CustomDemodulator(Demodulator):
    def demodulate(self, signal, time):
        # 实现自定义解调算法
        # ...
        return demodulated_phase
```

## 12. 测试与验证

### 12.1 运行单元测试

```bash
python -m pytest tests/ -v
```

### 12.2 生成测试报告

```bash
python -m pytest tests/ -v --html=test_report.html --self-contained-html
```

## 13. 总结

本仿真系统提供了一个完整的FOG仿真平台，支持从参数配置到结果分析的全流程仿真。系统采用模块化设计，具有良好的可扩展性和可维护性，可用于FOG的设计、性能分析和算法验证。

通过本仿真系统，用户可以：
- 理解FOG的基本工作原理
- 分析不同参数对FOG性能的影响
- 验证新的解调算法和信号处理方法
- 为实际FOG设计提供参考

## 14. 参考文献

[1] 章燕申. 光纤陀螺原理与技术[M]. 北京: 清华大学出版社, 2004.
[2] 张桂才, 王巍. 光纤陀螺技术[M]. 北京: 国防工业出版社, 2008.
[3] 王巍, 张桂才. 高精度光纤陀螺的关键技术[J]. 中国惯性技术学报, 2005, 13(5): 71-77.

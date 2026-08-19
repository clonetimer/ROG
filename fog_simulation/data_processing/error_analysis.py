import numpy as np

class ErrorAnalyzer:
    """
    误差分析类
    用于分析FOG仿真结果的误差，包括Allan方差分析、零漂计算、标度因数误差分析等
    
    Attributes:
        sampling_rate: 采样率 (Hz)
    """
    
    def __init__(self, sampling_rate=10000):
        """
        初始化误差分析器
        
        Args:
            sampling_rate: 采样率，默认10kHz
        """
        self.sampling_rate = sampling_rate
    
    def calculate_bias(self, signal):
        """
        计算信号的零偏（平均值）
        
        Args:
            signal: 输入信号
            
        Returns:
            bias: 零偏值
        """
        bias = np.mean(signal)
        return bias
    
    def calculate_bias_instability(self, signal):
        """
        计算零偏不稳定性（Allan方差最小值）
        
        Args:
            signal: 输入信号（角速度序列）
            
        Returns:
            bias_instability: 零偏不稳定性
            tau: 对应的相关时间
        """
        # 计算Allan方差
        tau, allan_var = self.calculate_allan_variance(signal)
        
        # 找到Allan方差最小值
        min_index = np.argmin(allan_var)
        bias_instability = np.sqrt(allan_var[min_index])
        
        return bias_instability, tau[min_index]
    
    def calculate_allan_variance(self, signal):
        """
        计算Allan方差
        
        Args:
            signal: 输入信号（角速度序列）
            
        Returns:
            tau: 相关时间数组 (s)
            allan_var: Allan方差数组
        """
        # 将信号转换为numpy数组
        signal_array = np.array(signal)
        
        # 确定最大平均次数
        max_m = len(signal_array) // 2
        
        # 初始化结果数组
        tau = []
        allan_var = []
        
        # 计算不同平均次数下的Allan方差
        for m in range(1, max_m):
            # 计算相关时间
            tau_m = m / self.sampling_rate
            
            # 将信号分割成m个样本的块
            num_blocks = len(signal_array) // m
            blocks = signal_array[:num_blocks * m].reshape(num_blocks, m)
            
            # 计算每个块的平均值
            block_averages = np.mean(blocks, axis=1)
            
            # 计算Allan方差
            variance = 0.5 * np.mean((block_averages[1:] - block_averages[:-1]) ** 2)
            
            tau.append(tau_m)
            allan_var.append(variance)
        
        return np.array(tau), np.array(allan_var)
    
    def calculate_scale_factor_error(self, measured_signal, reference_signal):
        """
        计算标度因数误差
        
        Args:
            measured_signal: 测量信号
            reference_signal: 参考信号
            
        Returns:
            scale_factor_error: 标度因数误差（百分比）
        """
        # 计算实际标度因数
        actual_scale_factor = np.mean(measured_signal) / np.mean(reference_signal)
        
        # 标度因数误差（假设理想标度因数为1）
        scale_factor_error = np.abs((actual_scale_factor - 1) / 1) * 100
        
        return scale_factor_error
    
    def calculate_random_walk(self, allan_var, tau):
        """
        从Allan方差计算随机游走系数
        
        Args:
            allan_var: Allan方差数组
            tau: 相关时间数组 (s)
            
        Returns:
            random_walk_coefficient: 随机游走系数
        """
        # 随机游走对应的Allan方差斜率为-0.5
        # 找到斜率接近-0.5的区域
        log_tau = np.log10(tau)
        log_allan_var = np.log10(allan_var)
        
        # 计算斜率
        slope = np.diff(log_allan_var) / np.diff(log_tau)
        
        # 找到斜率最接近-0.5的点
        target_slope = -0.5
        closest_index = np.argmin(np.abs(slope - target_slope))
        
        # 计算随机游走系数
        # 随机游走区域：allan_var = (N)^2 / tau，其中N为随机游走系数
        random_walk_coefficient = np.sqrt(allan_var[closest_index] * tau[closest_index])
        
        return random_walk_coefficient
    
    def calculate_angular_random_walk(self, signal):
        """
        计算角度随机游走
        
        Args:
            signal: 输入信号（角速度序列）
            
        Returns:
            angular_random_walk: 角度随机游走系数
        """
        # 计算Allan方差
        tau, allan_var = self.calculate_allan_variance(signal)
        
        # 计算随机游走系数
        angular_random_walk = self.calculate_random_walk(allan_var, tau)
        
        return angular_random_walk
    
    def calculate_rmse(self, measured_signal, reference_signal):
        """
        计算均方根误差（RMSE）
        
        Args:
            measured_signal: 测量信号
            reference_signal: 参考信号
            
        Returns:
            rmse: 均方根误差
        """
        rmse = np.sqrt(np.mean((measured_signal - reference_signal) ** 2))
        return rmse
    
    def calculate_max_error(self, measured_signal, reference_signal):
        """
        计算最大误差
        
        Args:
            measured_signal: 测量信号
            reference_signal: 参考信号
            
        Returns:
            max_error: 最大误差值
        """
        errors = np.abs(measured_signal - reference_signal)
        max_error = np.max(errors)
        return max_error
    
    def calculate_error_statistics(self, measured_signal, reference_signal):
        """
        计算完整的误差统计信息
        
        Args:
            measured_signal: 测量信号
            reference_signal: 参考信号
            
        Returns:
            error_stats: 误差统计字典
        """
        errors = measured_signal - reference_signal
        
        error_stats = {
            'mean_error': np.mean(errors),
            'rmse': self.calculate_rmse(measured_signal, reference_signal),
            'max_error': self.calculate_max_error(measured_signal, reference_signal),
            'std_error': np.std(errors),
            'bias': self.calculate_bias(errors)
        }
        
        return error_stats
    
    def set_sampling_rate(self, sampling_rate):
        """
        设置采样率
        
        Args:
            sampling_rate: 采样率 (Hz)
        """
        self.sampling_rate = sampling_rate

import numpy as np
import scipy.signal as sp_signal

class SignalProcessor:
    """
    信号处理类
    用于处理FOG仿真中的信号，包括噪声添加、滤波、信号放大等
    
    Attributes:
        sampling_rate: 采样率 (Hz)
    """
    
    def __init__(self, sampling_rate=10000):
        """
        初始化信号处理器
        
        Args:
            sampling_rate: 采样率，默认10kHz
        """
        self.sampling_rate = sampling_rate
    
    def add_noise(self, signal, noise_level):
        """
        向信号添加高斯噪声
        
        Args:
            signal: 原始信号
            noise_level: 噪声水平（相对于信号幅值的比例）
            
        Returns:
            noisy_signal: 带有噪声的信号
        """
        # 计算信号的标准差
        signal_std = np.std(signal)
        
        # 生成高斯噪声
        noise = np.random.normal(0, signal_std * noise_level, len(signal))
        
        # 添加噪声到信号
        noisy_signal = signal + noise
        
        return noisy_signal
    
    def low_pass_filter(self, signal, cutoff_frequency, order=4):
        """
        低通滤波
        
        Args:
            signal: 输入信号
            cutoff_frequency: 截止频率 (Hz)
            order: 滤波器阶数，默认4
            
        Returns:
            filtered_signal: 滤波后的信号
        """
        # 计算归一化截止频率
        nyquist = 0.5 * self.sampling_rate
        normalized_cutoff = cutoff_frequency / nyquist
        
        # 设计巴特沃斯低通滤波器
        b, a = sp_signal.butter(order, normalized_cutoff, btype='low', analog=False)
        
        # 应用滤波器
        filtered_signal = sp_signal.filtfilt(b, a, signal)
        
        return filtered_signal
    
    def high_pass_filter(self, signal, cutoff_frequency, order=4):
        """
        高通滤波
        
        Args:
            signal: 输入信号
            cutoff_frequency: 截止频率 (Hz)
            order: 滤波器阶数，默认4
            
        Returns:
            filtered_signal: 滤波后的信号
        """
        # 计算归一化截止频率
        nyquist = 0.5 * self.sampling_rate
        normalized_cutoff = cutoff_frequency / nyquist
        
        # 设计巴特沃斯高通滤波器
        b, a = sp_signal.butter(order, normalized_cutoff, btype='high', analog=False)
        
        # 应用滤波器
        filtered_signal = sp_signal.filtfilt(b, a, signal)
        
        return filtered_signal
    
    def band_pass_filter(self, signal, low_cutoff, high_cutoff, order=4):
        """
        带通滤波
        
        Args:
            signal: 输入信号
            low_cutoff: 低截止频率 (Hz)
            high_cutoff: 高截止频率 (Hz)
            order: 滤波器阶数，默认4
            
        Returns:
            filtered_signal: 滤波后的信号
        """
        # 计算归一化截止频率
        nyquist = 0.5 * self.sampling_rate
        low = low_cutoff / nyquist
        high = high_cutoff / nyquist
        
        # 设计巴特沃斯带通滤波器
        b, a = sp_signal.butter(order, [low, high], btype='band', analog=False)
        
        # 应用滤波器
        filtered_signal = sp_signal.filtfilt(b, a, signal)
        
        return filtered_signal
    
    def amplify_signal(self, signal, gain):
        """
        放大信号
        
        Args:
            signal: 输入信号
            gain: 放大增益
            
        Returns:
            amplified_signal: 放大后的信号
        """
        amplified_signal = signal * gain
        return amplified_signal
    
    def normalize_signal(self, signal):
        """
        归一化信号到[-1, 1]范围
        
        Args:
            signal: 输入信号
            
        Returns:
            normalized_signal: 归一化后的信号
        """
        signal_min = np.min(signal)
        signal_max = np.max(signal)
        
        if signal_max - signal_min == 0:
            return signal
        
        normalized_signal = 2 * (signal - signal_min) / (signal_max - signal_min) - 1
        return normalized_signal
    
    def calculate_snr(self, signal, noisy_signal):
        """
        计算信噪比（SNR）
        
        Args:
            signal: 原始信号
            noisy_signal: 带有噪声的信号
            
        Returns:
            snr: 信噪比 (dB)
        """
        # 计算信号功率
        signal_power = np.mean(signal ** 2)
        
        # 计算噪声功率
        noise_power = np.mean((noisy_signal - signal) ** 2)
        
        # 计算信噪比
        snr = 10 * np.log10(signal_power / noise_power)
        
        return snr
    
    def fft_analysis(self, signal):
        """
        对信号进行傅里叶变换分析
        
        Args:
            signal: 输入信号
            
        Returns:
            frequencies: 频率数组 (Hz)
            spectrum: 频谱幅值
        """
        # 计算FFT
        fft_result = np.fft.fft(signal)
        
        # 计算频率数组
        frequencies = np.fft.fftfreq(len(signal), 1/self.sampling_rate)
        
        # 计算频谱幅值
        spectrum = np.abs(fft_result) / len(signal) * 2
        
        # 只返回正频率部分
        positive_freq_idx = frequencies >= 0
        frequencies = frequencies[positive_freq_idx]
        spectrum = spectrum[positive_freq_idx]
        
        return frequencies, spectrum
    
    def set_sampling_rate(self, sampling_rate):
        """
        设置采样率
        
        Args:
            sampling_rate: 采样率 (Hz)
        """
        self.sampling_rate = sampling_rate

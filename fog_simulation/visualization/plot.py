import matplotlib.pyplot as plt
import numpy as np
import matplotlib
import warnings
import logging

# 设置matplotlib日志级别为ERROR，抑制WARNING级别的日志
logging.getLogger('matplotlib.mathtext').setLevel(logging.ERROR)

class Plotter:
    """
    可视化类
    用于FOG仿真结果的可视化，包括时间域信号图、频谱图、Allan方差图等
    
    Attributes:
        fig_size: 图表尺寸 (width, height)
        dpi: 图表分辨率
    """
    
    def __init__(self, fig_size=(10, 6), dpi=100):
        """
        初始化可视化类
        
        Args:
            fig_size: 图表尺寸，默认(10, 6)
            dpi: 图表分辨率，默认100
        """
        self.fig_size = fig_size
        self.dpi = dpi
        
        # 设置中文字体支持
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        
        # 解决数学字体警告问题
        matplotlib.rcParams['mathtext.fontset'] = 'stix'  # 使用STIX字体，包含更多数学符号
        matplotlib.rcParams['mathtext.default'] = 'regular'
        
        # 抑制所有matplotlib字体警告
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib.mathtext')
    
    def plot_time_domain(self, time, signal, title='时间域信号', xlabel='时间 (s)', ylabel='幅值',
                         signal_name='信号', save_path=None):
        """
        绘制时间域信号
        
        Args:
            time: 时间序列 (s)
            signal: 信号序列
            title: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            signal_name: 信号名称
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        plt.plot(time, signal, label=signal_name)
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend()
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_multiple_signals(self, time, signals, titles, xlabel='时间 (s)', ylabel='幅值',
                             signal_names=None, save_path=None):
        """
        绘制多个信号在同一图表中
        
        Args:
            time: 时间序列 (s)
            signals: 信号序列列表
            titles: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            signal_names: 信号名称列表
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        
        for i, signal in enumerate(signals):
            if signal_names:
                plt.plot(time, signal, label=signal_names[i])
            else:
                plt.plot(time, signal, label=f'信号{i+1}')
        
        plt.title(titles)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend()
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_spectrum(self, frequencies, spectrum, title='频谱图', xlabel='频率 (Hz)', ylabel='幅值',
                     save_path=None):
        """
        绘制频谱图
        
        Args:
            frequencies: 频率数组 (Hz)
            spectrum: 频谱幅值数组
            title: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        plt.plot(frequencies, spectrum)
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_allan_variance(self, tau, allan_var, title='Allan方差图', xlabel='相关时间 τ (s)',
                           ylabel='Allan方差', save_path=None):
        """
        绘制Allan方差图（双对数坐标）
        
        Args:
            tau: 相关时间数组 (s)
            allan_var: Allan方差数组
            title: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        plt.loglog(tau, np.sqrt(allan_var))
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, which='both', linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_error_comparison(self, measured_signal, reference_signal, time, title='误差对比图',
                             xlabel='时间 (s)', ylabel='角速度 (rad/s)',
                             measured_name='测量信号', reference_name='参考信号',
                             save_path=None):
        """
        绘制测量信号与参考信号的对比图
        
        Args:
            measured_signal: 测量信号
            reference_signal: 参考信号
            time: 时间序列 (s)
            title: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            measured_name: 测量信号名称
            reference_name: 参考信号名称
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        plt.plot(time, measured_signal, label=measured_name)
        plt.plot(time, reference_signal, label=reference_name, linestyle='--')
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend()
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_error_histogram(self, errors, title='误差直方图', xlabel='误差', ylabel='频次',
                           bins=50, save_path=None):
        """
        绘制误差直方图
        
        Args:
            errors: 误差数组
            title: 图表标题
            xlabel: x轴标签
            ylabel: y轴标签
            bins: 直方图 bin 数量
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        plt.hist(errors, bins=bins, alpha=0.7, edgecolor='black')
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_error_stats(self, error_stats, title='误差统计', save_path=None):
        """
        绘制误差统计条形图
        
        Args:
            error_stats: 误差统计字典，包含mean_error, rmse, max_error, std_error, bias
            title: 图表标题
            save_path: 保存路径，默认不保存
        """
        plt.figure(figsize=self.fig_size, dpi=self.dpi)
        
        # 提取误差统计数据
        stats = list(error_stats.values())
        labels = list(error_stats.keys())
        
        # 替换标签为中文
        label_mapping = {
            'mean_error': '平均误差',
            'rmse': '均方根误差',
            'max_error': '最大误差',
            'std_error': '标准误差',
            'bias': '零偏'
        }
        
        chinese_labels = [label_mapping.get(label, label) for label in labels]
        
        # 绘制条形图
        bars = plt.bar(chinese_labels, stats, alpha=0.7, color=['blue', 'green', 'red', 'purple', 'orange'])
        plt.title(title)
        plt.ylabel('误差值')
        plt.grid(True, linestyle='--', alpha=0.7, axis='y')
        
        # 在条形图上添加数值标签
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height, f'{height:.6f}',
                    ha='center', va='bottom', rotation=45)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def plot_fog_signals(self, time, angular_velocity, phase_difference, interference_intensity, 
                         title='FOG信号分析', save_path=None):
        """
        绘制三行一列的图表，显示角速度、相位差和干涉光强
        
        Args:
            time: 时间序列 (s)
            angular_velocity: 角速度序列 (rad/s)
            phase_difference: 相位差序列 (rad)
            interference_intensity: 干涉光强序列 (W)
            title: 图表标题
            save_path: 保存路径，默认不保存
        """
        # 创建三行一列的子图
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(self.fig_size[0], self.fig_size[1]*1.5), 
                                            dpi=self.dpi, sharex=True)
        
        # 绘制角速度
        ax1.plot(time, angular_velocity, 'b-', linewidth=1.5)
        ax1.set_ylabel('角速度 (rad/s)')
        ax1.set_title('角速度输入')
        ax1.grid(True, linestyle='--', alpha=0.7)
        
        # 绘制相位差
        ax2.plot(time, phase_difference, 'r-', linewidth=1.5)
        ax2.set_ylabel('相位差 (rad)')
        ax2.set_title('Sagnac相位差')
        ax2.grid(True, linestyle='--', alpha=0.7)
        
        # 绘制干涉光强
        ax3.plot(time, interference_intensity, 'g-', linewidth=1.5)
        ax3.set_xlabel('时间 (s)')
        ax3.set_ylabel('光强 (W)')
        ax3.set_title('干涉光强')
        ax3.grid(True, linestyle='--', alpha=0.7)
        
        # 设置总标题
        fig.suptitle(title, fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.96])  # 为总标题留出空间
        
        if save_path:
            plt.savefig(save_path, dpi=self.dpi, bbox_inches='tight')
        
        plt.close()
    
    def set_figure_size(self, fig_size):
        """
        设置图表尺寸
        
        Args:
            fig_size: 图表尺寸 (width, height)
        """
        self.fig_size = fig_size
    
    def set_dpi(self, dpi):
        """
        设置图表分辨率
        
        Args:
            dpi: 图表分辨率
        """
        self.dpi = dpi

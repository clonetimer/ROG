import numpy as np
import logging
from dataclasses import dataclass
from typing import Dict, Any, Optional, Callable

# 配置日志
logger = logging.getLogger('FOG_FAULT_INJECTION')

@dataclass
class FMEAEntry:
    """
    FMEA表格条目数据结构
    
    Attributes:
        failure_mode: 故障模式描述
        potential_causes: 潜在原因列表
        failure_effects: 故障影响列表
        severity: 严重度(1-10)
        occurrence: 发生概率(1-10)
        detection: 检测难度(1-10)
        rpn: 风险优先数(RPN = 严重度 × 发生概率 × 检测难度)
    """
    failure_mode: str
    potential_causes: list
    failure_effects: list
    severity: int
    occurrence: int
    detection: int
    rpn: int

class FaultInjector:
    """
    故障注入器基类
    用于向FOG仿真系统注入各种故障
    
    Attributes:
        name: 故障注入器名称
        description: 故障注入器描述
        fmea_data: FMEA分析数据
        fault_active: 故障是否激活
        fault_parameters: 故障参数
    """
    
    def __init__(self, name: str, description: str, fmea_data: FMEAEntry):
        """
        初始化故障注入器
        
        Args:
            name: 故障注入器名称
            description: 故障注入器描述
            fmea_data: FMEA分析数据
        """
        self.name = name
        self.description = description
        self.fmea_data = fmea_data
        self.fault_active = False
        self.fault_parameters = {}
        
        logger.info(f"初始化故障注入器: {self.name}")
    
    def activate_fault(self, **kwargs):
        """
        激活故障
        
        Args:
            **kwargs: 故障参数
        """
        self.fault_active = True
        self.fault_parameters.update(kwargs)
        logger.info(f"激活故障: {self.name}")
    
    def deactivate_fault(self):
        """
        停用故障
        """
        self.fault_active = False
        logger.info(f"停用故障: {self.name}")
    
    def inject_fault(self, component: Any, time: float) -> Any:
        """
        注入故障到指定组件
        
        Args:
            component: 要注入故障的组件
            time: 当前仿真时间
            
        Returns:
            注入故障后的组件
        """
        raise NotImplementedError("子类必须实现inject_fault方法")
    
    def validate_fault(self, data: Dict[str, Any]) -> bool:
        """
        验证故障是否被正确注入
        
        Args:
            data: 包含故障前后数据的字典
            
        Returns:
            故障是否被正确注入
        """
        raise NotImplementedError("子类必须实现validate_fault方法")
    
    def get_fmea_report(self) -> Dict[str, Any]:
        """
        获取FMEA分析报告
        
        Returns:
            FMEA报告字典
        """
        return {
            'failure_mode': self.fmea_data.failure_mode,
            'potential_causes': self.fmea_data.potential_causes,
            'failure_effects': self.fmea_data.failure_effects,
            'severity': self.fmea_data.severity,
            'occurrence': self.fmea_data.occurrence,
            'detection': self.fmea_data.detection,
            'rpn': self.fmea_data.rpn
        }
    
    def get_fault_info(self) -> Dict[str, Any]:
        """
        获取故障信息
        
        Returns:
            故障信息字典
        """
        return {
            'name': self.name,
            'description': self.description,
            'fault_active': self.fault_active,
            'fault_parameters': self.fault_parameters,
            'fmea_data': self.get_fmea_report()
        }

class FaultSimulation:
    """
    故障仿真管理类
    用于管理多个故障注入器并执行故障仿真
    
    Attributes:
        fault_injectors: 故障注入器列表
    """
    
    def __init__(self):
        """
        初始化故障仿真管理类
        """
        self.fault_injectors = []
        logger.info("初始化故障仿真管理器")
    
    def add_fault_injector(self, injector: FaultInjector):
        """
        添加故障注入器
        
        Args:
            injector: 故障注入器实例
        """
        self.fault_injectors.append(injector)
        logger.info(f"添加故障注入器: {injector.name}")
    
    def remove_fault_injector(self, injector_name: str):
        """
        移除故障注入器
        
        Args:
            injector_name: 故障注入器名称
        """
        self.fault_injectors = [inj for inj in self.fault_injectors if inj.name != injector_name]
        logger.info(f"移除故障注入器: {injector_name}")
    
    def activate_fault(self, injector_name: str, **kwargs):
        """
        激活指定故障
        
        Args:
            injector_name: 故障注入器名称
            **kwargs: 故障参数
        """
        for injector in self.fault_injectors:
            if injector.name == injector_name:
                injector.activate_fault(**kwargs)
                return True
        logger.warning(f"未找到故障注入器: {injector_name}")
        return False
    
    def deactivate_fault(self, injector_name: str):
        """
        停用指定故障
        
        Args:
            injector_name: 故障注入器名称
        """
        for injector in self.fault_injectors:
            if injector.name == injector_name:
                injector.deactivate_fault()
                return True
        logger.warning(f"未找到故障注入器: {injector_name}")
        return False
    
    def deactivate_all_faults(self):
        """
        停用所有故障
        """
        for injector in self.fault_injectors:
            injector.deactivate_fault()
        logger.info("停用所有故障")
    
    def inject_faults(self, component: Any, time: float) -> Any:
        """
        向组件注入所有激活的故障
        
        Args:
            component: 要注入故障的组件
            time: 当前仿真时间
            
        Returns:
            注入故障后的组件
        """
        modified_component = component
        for injector in self.fault_injectors:
            if injector.fault_active:
                modified_component = injector.inject_fault(modified_component, time)
        return modified_component
    
    def validate_faults(self, data: Dict[str, Any]) -> Dict[str, bool]:
        """
        验证所有故障是否被正确注入
        
        Args:
            data: 包含故障前后数据的字典
            
        Returns:
            故障验证结果字典
        """
        validation_results = {}
        for injector in self.fault_injectors:
            if injector.fault_active:
                validation_results[injector.name] = injector.validate_fault(data)
        return validation_results
    
    def get_fmea_reports(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有故障的FMEA报告
        
        Returns:
            所有故障的FMEA报告字典
        """
        reports = {}
        for injector in self.fault_injectors:
            reports[injector.name] = injector.get_fmea_report()
        return reports
    
    def get_active_faults(self) -> list:
        """
        获取所有激活的故障
        
        Returns:
            激活故障列表
        """
        return [injector for injector in self.fault_injectors if injector.fault_active]
    
    def get_fault_injectors_info(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有故障注入器的信息
        
        Returns:
            故障注入器信息字典
        """
        info = {}
        for injector in self.fault_injectors:
            info[injector.name] = injector.get_fault_info()
        return info

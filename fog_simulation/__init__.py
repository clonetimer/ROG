# fog_simulation package

# Import core modules
from fog_simulation.core.sagnac import Sagnac
from fog_simulation.core.interferometer import Interferometer
from fog_simulation.core.modulation import PhaseModulator, Demodulator

# Import config
from fog_simulation.config.config import FOGConfig

# Import data processing modules
from fog_simulation.data_processing.signal_processing import SignalProcessor
from fog_simulation.data_processing.error_analysis import ErrorAnalyzer

# Import visualization module
from fog_simulation.visualization.plot import Plotter

# Import fault simulation module
from fog_simulation.fault_simulation import FaultInjector, FaultSimulation, FMEAEntry

__all__ = [
    # Core modules
    'Sagnac',
    'Interferometer',
    'PhaseModulator',
    'Demodulator',
    # Config
    'FOGConfig',
    # Data processing
    'SignalProcessor',
    'ErrorAnalyzer',
    # Visualization
    'Plotter',
    # Fault simulation
    'FaultInjector',
    'FaultSimulation',
    'FMEAEntry',
]
import json
import time
import subprocess
import os
from datetime import datetime
import logging

# 配置日志（仅用于打印监控自身的错误，不影响业务日志）
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """轻量级性能监控器"""
    
    def __init__(self, log_file="logs/performance.log"):
        self.log_file = log_file
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            try:
                os.makedirs(log_dir)
            except OSError as e:
                logger.error(f"无法创建日志目录 {log_dir}: {e}")
        
    def get_gpu_stats(self):
        """获取 GPU 状态 (utilization, memory, temperature)"""
        try:
            # 使用 nvidia-smi 查询，设置超时防止卡死
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu', 
                 '--format=csv,noheader,nounits'],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                values = result.stdout.strip().split(', ')
                return {
                    'gpu_util': int(values[0]),      # GPU 利用率 %
                    'mem_used_mb': int(values[1]),   # 显存已用
                    'mem_total_mb': int(values[2]),  # 显存总量
                    'temp_c': int(values[3])         # 温度
                }
        except FileNotFoundError:
            logger.warning("未找到 nvidia-smi 命令")
        except subprocess.TimeoutExpired:
            logger.warning("nvidia-smi 查询超时")
        except Exception as e:
            logger.error(f"获取 GPU 状态失败: {e}")
        return None
    
    def log_request(self, endpoint, latency_ms, success=True, error_msg=None, extra=None):
        """
        记录单次请求的性能数据
        
        :param endpoint: 端点名称 (如 'chat_completion', 'embeddings')
        :param latency_ms: 耗时 (毫秒)
        :param success: 是否成功
        :param error_msg: 错误信息 (可选)
        :param extra: 额外数据字典 (可选)
        """
        stats = {
            'timestamp': datetime.now().isoformat(),
            'endpoint': endpoint,
            'latency_ms': round(latency_ms, 2),
            'success': success,
            'gpu_stats': self.get_gpu_stats()
        }
        
        if error_msg:
            stats['error'] = error_msg
        
        if extra:
            stats.update(extra)
            
        try:
            # 追加写入 JSON 格式 (每行一个 JSON 对象，便于解析)
            with open(self.log_file, 'a') as f:
                f.write(json.dumps(stats) + '\n')
        except Exception as e:
            logger.error(f"写入性能日志失败: {e}")

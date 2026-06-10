"""ADB 客户端封装"""
import subprocess
import shlex


class ADBClient:
    """封装 ADB 命令执行，支持指定设备"""

    def __init__(self, device_id=None):
        self.device_id = device_id
        self.base_cmd = ['adb']
        if device_id:
            self.base_cmd.extend(['-s', device_id])

    def run(self, shell_cmd, timeout=30):
        """
        执行 adb shell 命令

        Args:
            shell_cmd: 要执行的 shell 命令字符串
            timeout: 超时秒数

        Returns:
            (stdout, stderr, returncode)
        """
        full_cmd = self.base_cmd + ['shell'] + shlex.split(shell_cmd)
        try:
            result = subprocess.run(
                full_cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding='utf-8',
                errors='ignore'
            )
            return result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired:
            return "", "Command timeout", 1
        except Exception as e:
            return "", str(e), 1

    @staticmethod
    def get_devices():
        """获取已连接并授权的设备列表"""
        result = subprocess.run(
            ['adb', 'devices'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        devices = []
        for line in result.stdout.strip().split('\n')[1:]:
            if '\t' in line:
                serial, status = line.split('\t')
                if status.strip() == 'device':
                    devices.append(serial.strip())
        return devices

    def check_connection(self):
        """检查当前设备是否连接正常"""
        stdout, stderr, rc = self.run("echo connected")
        return rc == 0 and "connected" in stdout

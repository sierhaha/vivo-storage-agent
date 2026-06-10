"""存储扫描模块"""
import re


class StorageScanner:
    """负责执行各种 ADB 扫描命令，获取原始数据"""

    def __init__(self, adb_client):
        self.adb = adb_client

    def get_disk_usage(self):
        """
        获取 /data 分区全局使用情况
        对应 Linux df -h 命令
        """
        stdout, stderr, rc = self.adb.run("df -h /data")
        if rc != 0:
            return {'error': stderr or 'Failed to get disk usage'}

        lines = stdout.strip().split('\n')
        if len(lines) < 2:
            return {}

        # df 输出格式：Filesystem Size Used Avail Use% Mounted on
        parts = lines[1].split()
        if len(parts) >= 6:
            return {
                'filesystem': parts[0],
                'size': parts[1],
                'used': parts[2],
                'available': parts[3],
                'use_percent': parts[4],
                'mount': parts[5]
            }
        return {}

    def scan_sdcard_dirs(self, top_n=20):
        """
        扫描 /storage/emulated/0 下各目录占用
        注意：Scoped Storage 下 Android/data/ 可能受限
        使用 du -sk (KB) + sort -rn 避免 Android busybox 不支持 sort -h 的问题
        """
        stdout, stderr, rc = self.adb.run(
            f"du -sk /storage/emulated/0/*/ 2>/dev/null | sort -rn | head -n {top_n}"
        )
        if rc != 0:
            return []

        entries = []
        for line in stdout.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            # du -sk 输出："5946821\t/storage/emulated/0/DCIM/"
            if '\t' in line:
                kb_str, path = line.split('\t', 1)
                try:
                    kb = int(kb_str.strip())
                except ValueError:
                    continue
                entries.append({
                    'size': self._human_size(kb * 1024),
                    'size_kb': kb,
                    'path': path.strip()
                })
            elif ' ' in line:
                parts = line.split()
                try:
                    kb = int(parts[0])
                except ValueError:
                    continue
                entries.append({
                    'size': self._human_size(kb * 1024),
                    'size_kb': kb,
                    'path': ' '.join(parts[1:])
                })
        return entries

    @staticmethod
    def _human_size(bytes_val):
        """将字节数转为人类可读格式"""
        if bytes_val >= 1024 ** 4:
            return f"{bytes_val / (1024 ** 4):.1f}T"
        elif bytes_val >= 1024 ** 3:
            return f"{bytes_val / (1024 ** 3):.1f}G"
        elif bytes_val >= 1024 ** 2:
            return f"{bytes_val / (1024 ** 2):.1f}M"
        elif bytes_val >= 1024:
            return f"{bytes_val / 1024:.1f}K"
        return f"{bytes_val}B"

    def find_large_files(self, min_size_mb=100, max_results=50):
        """
        找出外部存储中大于阈值的文件
        路径：/storage/emulated/0 (FUSE 层，用户可见)
        """
        stdout, stderr, rc = self.adb.run(
            f"find /storage/emulated/0 -type f -size +{min_size_mb}M "
            f"-exec ls -lh {{}} + 2>/dev/null | head -n {max_results}"
        )
        if rc != 0:
            return []

        files = []
        for line in stdout.strip().split('\n'):
            parts = line.split()
            if len(parts) >= 9:
                files.append({
                    'permissions': parts[0],
                    'owner': parts[2],
                    'group': parts[3],
                    'size': parts[4],
                    'date': ' '.join(parts[5:8]),
                    'path': ' '.join(parts[8:])
                })
        return files

    def get_app_list(self):
        """获取第三方应用包名列表"""
        stdout, _, _ = self.adb.run("pm list packages -3")
        packages = []
        for line in stdout.strip().split('\n'):
            if line.startswith('package:'):
                packages.append(line.split(':')[1])
        return packages

    def get_app_external_storage(self, packages, limit=30):
        """
        获取应用在外部存储私有目录的占用
        路径：/sdcard/Android/data/<package>/
        注意：Android 11+ 下 shell 用户可能无法访问其他应用的此目录
        结果按大小降序排列
        """
        results = []
        for pkg in packages[:limit]:
            path = f"/sdcard/Android/data/{pkg}/"
            stdout, _, rc = self.adb.run(f"du -sk {path} 2>/dev/null")
            if rc == 0 and stdout.strip():
                try:
                    kb = int(stdout.strip().split()[0])
                    results.append({
                        'package': pkg,
                        'external_size': self._human_size(kb * 1024),
                        'size_kb': kb,
                        'path': path
                    })
                except (ValueError, IndexError):
                    pass

        # 按大小降序排列
        results.sort(key=lambda x: x['size_kb'], reverse=True)
        return results

    def get_system_info(self):
        """获取基础系统信息"""
        stdout, _, _ = self.adb.run("getprop ro.product.model")
        model = stdout.strip()
        stdout, _, _ = self.adb.run("getprop ro.build.version.release")
        android_ver = stdout.strip()
        stdout, _, _ = self.adb.run("getprop ro.build.version.sdk")
        sdk = stdout.strip()
        return {
            'model': model,
            'android_version': android_ver,
            'sdk_level': sdk
        }

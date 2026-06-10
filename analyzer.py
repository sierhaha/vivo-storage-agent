"""数据分析模块"""


class StorageAnalyzer:
    """对扫描原始数据进行加工、排序、统计"""

    @staticmethod
    def parse_size_to_mb(size_str):
        """
        将 du -sh 返回的大小字符串转为 MB 数值
        例如："4.5G" -> 4608, "200M" -> 200, "1.2K" -> 0.001
        """
        if not size_str:
            return 0
        size_str = size_str.strip().upper()
        try:
            if size_str.endswith('G'):
                return float(size_str[:-1]) * 1024
            elif size_str.endswith('M'):
                return float(size_str[:-1])
            elif size_str.endswith('K'):
                return float(size_str[:-1]) / 1024
            else:
                return float(size_str) / (1024 * 1024)
        except ValueError:
            return 0

    def rank_dirs_by_size(self, dir_entries):
        """对目录列表按大小排序（已经是 sort -rh 的结果，这里做补充过滤）"""
        return dir_entries

    def identify_storage_hotspots(self, dir_entries, threshold_mb=500):
        """识别超过阈值的热点目录，使用 size_kb 精确计算"""
        hotspots = []
        for entry in dir_entries:
            kb = entry.get('size_kb', 0) or 0
            mb = kb / 1024
            if mb >= threshold_mb:
                hotspots.append({
                    **entry,
                    'size_mb': round(mb, 2)
                })
        return hotspots

    def analyze_file_types(self, large_files):
        """分析大文件的类型分布"""
        type_stats = {}
        for f in large_files:
            path = f.get('path', '')
            ext = path.split('.')[-1].lower() if '.' in path else 'no_extension'
            type_stats[ext] = type_stats.get(ext, 0) + 1
        return type_stats

    def calculate_usage_pressure(self, disk_usage):
        """计算存储压力指数"""
        percent_str = disk_usage.get('use_percent', '0%').replace('%', '')
        try:
            percent = float(percent_str)
            if percent >= 90:
                return 'critical', '存储空间严重不足，建议立即清理'
            elif percent >= 75:
                return 'warning', '存储空间紧张，建议清理大文件'
            elif percent >= 50:
                return 'moderate', '存储空间适中，注意定期维护'
            else:
                return 'good', '存储空间充足'
        except ValueError:
            return 'unknown', '无法评估'

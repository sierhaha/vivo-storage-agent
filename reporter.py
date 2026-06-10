"""报告生成模块"""
import json
import os
from datetime import datetime


class ReportGenerator:
    """生成人类可读文本报告和机器可读 JSON 报告"""

    def __init__(self, output_dir='./reports'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(self, data):
        """
        生成报告文件

        Returns:
            (json_path, txt_path)
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # JSON 报告（供 AI Agent / Dify 解析）
        json_path = os.path.join(self.output_dir, f"vivo_storage_{timestamp}.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # 文本报告（人类可读）
        txt_path = os.path.join(self.output_dir, f"vivo_storage_{timestamp}.txt")
        with open(txt_path, 'w', encoding='utf-8') as f:
            self._write_text_report(f, data)

        return json_path, txt_path

    def _write_text_report(self, f, data):
        """写入文本格式报告"""
        f.write("=" * 65 + "\n")
        f.write("          vivo 手机存储分析报告\n")
        f.write("=" * 65 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"设备型号: {data.get('system_info', {}).get('model', 'Unknown')}\n")
        f.write(f"Android 版本: {data.get('system_info', {}).get('android_version', 'Unknown')} "
                f"(API {data.get('system_info', {}).get('sdk_level', 'Unknown')})\n")
        f.write("=" * 65 + "\n\n")

        # 1. 全局概览
        du = data.get('disk_usage', {})
        pressure = data.get('pressure', {})
        f.write("【一、全局存储概览】\n")
        f.write(f"  文件系统: {du.get('filesystem', 'N/A')}\n")
        f.write(f"  总空间:   {du.get('size', 'N/A')}\n")
        f.write(f"  已用:     {du.get('used', 'N/A')}\n")
        f.write(f"  可用:     {du.get('available', 'N/A')}\n")
        f.write(f"  使用率:   {du.get('use_percent', 'N/A')}\n")
        f.write(f"  状态评估: [{pressure.get('level', 'unknown').upper()}] {pressure.get('message', '')}\n\n")

        # 2. 目录占用 TOP
        f.write(f"【二、目录占用 TOP {len(data.get('top_dirs', []))}】\n")
        f.write(f"{'排名':<4} {'大小':<10} {'路径'}\n")
        f.write("-" * 65 + "\n")
        for i, entry in enumerate(data.get('top_dirs', []), 1):
            f.write(f"{i:<4} {entry['size']:<10} {entry['path']}\n")
        f.write("\n")

        # 3. 热点目录（超过 500MB）
        hotspots = data.get('hotspots', [])
        if hotspots:
            f.write("【三、存储热点（>500MB）】\n")
            for h in hotspots:
                f.write(f"  {h['size']:<10} ({h['size_mb']:>8.2f} MB)  {h['path']}\n")
            f.write("\n")

        # 4. 大文件扫描
        large_files = data.get('large_files', [])
        f.write(f"【四、大文件扫描 (>100MB) 共 {len(large_files)} 个】\n")
        if large_files:
            f.write(f"{'大小':<10} {'路径'}\n")
            f.write("-" * 65 + "\n")
            for lf in large_files:
                f.write(f"{lf['size']:<10} {lf['path']}\n")
        else:
            f.write("  未发现超过 100MB 的单个文件\n")
        f.write("\n")

        # 5. 文件类型分布
        type_stats = data.get('file_type_stats', {})
        if type_stats:
            f.write("【五、大文件类型分布】\n")
            for ext, count in sorted(type_stats.items(), key=lambda x: x[1], reverse=True):
                f.write(f"  .{ext}: {count} 个\n")
            f.write("\n")

        # 6. 应用外部存储
        apps = data.get('app_storage', [])
        f.write(f"【六、应用外部存储占用 (Android/data/) 共 {len(apps)} 个】\n")
        f.write("注意: Android 11+ 部分应用目录可能因 Scoped Storage 无法访问\n")
        f.write(f"{'大小':<10} {'包名'}\n")
        f.write("-" * 65 + "\n")
        for app in apps:
            f.write(f"{app['external_size']:<10} {app['package']}\n")
        f.write("\n")

        # 7. 理论映射验证
        f.write("【七、路径理论验证】\n")
        f.write("  /sdcard              -> /storage/self/primary\n")
        f.write("  /storage/self/primary -> /storage/emulated/0\n")
        f.write("  /storage/emulated/0   -> /data/media/0 (FUSE 真实物理路径)\n")
        f.write("  /data/data/           -> 应用沙盒 (需 Root 访问)\n\n")

        f.write("=" * 65 + "\n")
        f.write("报告生成完毕。JSON 文件可供 Dify / AI Agent 进一步分析。\n")
        f.write("=" * 65 + "\n")

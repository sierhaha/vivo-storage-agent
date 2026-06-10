#!/usr/bin/env python3
"""
vivo 手机存储分析 Agent

前六课知识综合运用：
- 第一课: 分区与 FUSE 挂载
- 第二课: /sdcard 软链接与路径映射
- 第三课: 沙盒机制与 UID 隔离
- 第四课: Scoped Storage 权限限制
- 第五课: ADB 命令实践
- 第六课: Root 禁区与系统分区

本脚本无需 Root，仅需 ADB 调试权限。
"""
import sys
import os
from datetime import datetime

# 确保模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import SCAN_TOP_N, LARGE_FILE_MB, LARGE_FILE_MAX, APP_SCAN_LIMIT, REPORT_DIR
from adb_client import ADBClient
from scanner import StorageScanner
from analyzer import StorageAnalyzer
from reporter import ReportGenerator
from report_html import generate_html_report


def main():
    print("=" * 60)
    print("vivo 手机存储分析 Agent")
    print("=" * 60)

    # 1. 设备检测
    devices = ADBClient.get_devices()
    if not devices:
        print("[错误] 未检测到已连接的 Android 设备。")
        print("请检查：")
        print("  1. vivo 手机是否通过数据线连接电脑")
        print("  2. 手机是否开启 USB 调试并已授权")
        print("  3. ADB 驱动是否安装正确")
        print("  4. 尝试执行: adb devices")
        return 1

    if len(devices) > 1:
        print(f"[提示] 检测到多台设备: {devices}")
        print("默认使用第一台，如需指定请在 ADBClient 中传入 device_id")

    device_id = devices[0]
    print(f"[成功] 已连接设备: {device_id}")

    # 2. 初始化组件
    adb = ADBClient(device_id)
    scanner = StorageScanner(adb)
    analyzer = StorageAnalyzer()
    reporter = ReportGenerator(REPORT_DIR)

    # 3. 执行扫描
    print("\n[1/6] 获取系统信息...")
    sys_info = scanner.get_system_info()
    print(f"       型号: {sys_info['model']}, Android: {sys_info['android_version']}")

    print("[2/6] 获取全局存储概览...")
    disk_usage = scanner.get_disk_usage()
    if 'error' in disk_usage:
        print(f"       错误: {disk_usage['error']}")
    else:
        print(f"       总空间: {disk_usage['size']}, 已用: {disk_usage['used']}, "
              f"可用: {disk_usage['available']}, 使用率: {disk_usage['use_percent']}")

    print(f"[3/6] 扫描目录占用 (Top {SCAN_TOP_N})...")
    top_dirs = scanner.scan_sdcard_dirs(top_n=SCAN_TOP_N)
    print(f"       发现 {len(top_dirs)} 个目录")

    print(f"[4/6] 扫描大文件 (>{LARGE_FILE_MB}MB)...")
    large_files = scanner.find_large_files(
        min_size_mb=LARGE_FILE_MB,
        max_results=LARGE_FILE_MAX
    )
    print(f"       发现 {len(large_files)} 个大文件")

    print("[5/6] 分析应用外部存储...")
    app_packages = scanner.get_app_list()
    print(f"       发现 {len(app_packages)} 个第三方应用")
    app_storage = scanner.get_app_external_storage(app_packages, limit=APP_SCAN_LIMIT)
    print(f"       成功扫描 {len(app_storage)} 个应用的外部存储")

    # 4. 数据分析
    print("[6/6] 数据分析与报告生成...")
    pressure_level, pressure_msg = analyzer.calculate_usage_pressure(disk_usage)
    hotspots = analyzer.identify_storage_hotspots(top_dirs, threshold_mb=500)
    file_type_stats = analyzer.analyze_file_types(large_files)

    # 5. 组装数据
    report_data = {
        'system_info': sys_info,
        'disk_usage': disk_usage,
        'pressure': {
            'level': pressure_level,
            'message': pressure_msg
        },
        'top_dirs': top_dirs,
        'hotspots': hotspots,
        'large_files': large_files,
        'file_type_stats': file_type_stats,
        'app_storage': app_storage,
        'metadata': {
            'scan_top_n': SCAN_TOP_N,
            'large_file_threshold_mb': LARGE_FILE_MB,
            'app_scan_limit': APP_SCAN_LIMIT,
            'scan_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    }

    # 6. 生成报告
    json_path, txt_path = reporter.generate(report_data)
    html_path = generate_html_report(report_data, json_path)

    print("\n" + "=" * 60)
    print("扫描完成!")
    print("=" * 60)
    print(f"JSON 报告: {os.path.abspath(json_path)}")
    print(f"文本报告: {os.path.abspath(txt_path)}")
    print(f"HTML 报告: {html_path}")
    print("=" * 60)

    # 7. 控制台摘要输出
    print("\n【存储压力】")
    print(f"  [{pressure_level.upper()}] {pressure_msg}")

    print("\n【目录占用 TOP 5】")
    for i, d in enumerate(top_dirs[:5], 1):
        print(f"  {i}. {d['size']:>8s}  {d['path']}")

    if hotspots:
        print("\n【建议清理的热点】")
        for h in hotspots[:3]:
            print(f"  - {h['path']} ({h['size']})")

    print("\n提示: 将生成的 JSON 文件上传给 AI Agent，可进行深度分析和清理建议。")
    return 0


if __name__ == '__main__':
    sys.exit(main())

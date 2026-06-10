#!/usr/bin/env python3
"""从 JSON 报告数据生成可视化 HTML 报告"""
import json
import os
import glob


def generate_html_report(report_data, json_path):
    """从报告数据生成 HTML 文件，与 JSON 报告同目录
    
    Args:
        report_data: 报告数据字典
        json_path: 同次运行的 JSON 报告路径（用于推断输出路径）
    
    Returns:
        HTML 文件绝对路径
    """
    html = _build_html(report_data)
    html_path = json_path.replace('.json', '.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return os.path.abspath(html_path)


def load_latest_json(report_dir='./reports'):
    """加载最新的 JSON 报告"""
    files = sorted(glob.glob(os.path.join(report_dir, 'vivo_storage_*.json')))
    if not files:
        print(f"[错误] 在 {report_dir}/ 下未找到 JSON 报告")
        return None
    latest = files[-1]
    with open(latest, 'r', encoding='utf-8') as f:
        return json.load(f), latest


def _build_html(data):
    du = data['disk_usage']
    pressure = data['pressure']
    used_pct = du.get('use_percent', '91%').replace('%', '')

    # 目录条形图数据（top 10）
    dir_bars = ""
    max_kb = max((d.get('size_kb', 0) for d in data['top_dirs']), default=1)
    for d in data['top_dirs'][:10]:
        kb = d.get('size_kb', 0)
        pct = (kb / max_kb) * 100
        name = d['path'].split('/')[-1] or d['path']
        dir_bars += f"""
        <div class="bar-row">
            <span class="bar-label">{name}</span>
            <div class="bar-track">
                <div class="bar-fill" style="width:{pct:.1f}%"></div>
            </div>
            <span class="bar-value">{d['size']}</span>
        </div>"""

    # 应用存储条形图
    app_bars = ""
    if data.get('app_storage'):
        max_app_kb = max((a.get('size_kb', 0) for a in data['app_storage']), default=1)
        for a in data['app_storage'][:15]:
            kb = a.get('size_kb', 0)
            pct = (kb / max_app_kb) * 100
            name = a['package'].split('.')[-1] if '.' in a['package'] else a['package']
            app_bars += f"""
            <div class="bar-row">
                <span class="bar-label">{name}</span>
                <div class="bar-track">
                    <div class="bar-fill app-bar" style="width:{pct:.1f}%"></div>
                </div>
                <span class="bar-value">{a['external_size']}</span>
            </div>"""

    # 大文件表格
    large_rows = ""
    for f in data.get('large_files', []):
        large_rows += f"""
        <tr>
            <td class="size-cell">{f['size']}</td>
            <td>{f['path']}</td>
        </tr>"""

    # 热点列表
    hotspots = ""
    for h in data.get('hotspots', []):
        hotspots += f'<li><span class="hotspot-size">{h["size"]}</span> {h["path"]}</li>'

    # 文件类型标签
    type_chips = ""
    for ext, count in sorted(data.get('file_type_stats', {}).items(), key=lambda x: x[1], reverse=True):
        type_chips += f'<div class="type-chip">.<span>{ext}</span> × {count}</div>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>vivo 存储分析报告</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: #0f1117; color: #e1e4e8; padding: 20px;
    }}
    .container {{ max-width: 900px; margin: 0 auto; }}
    .header {{
        background: linear-gradient(135deg, #1a1d27, #252836);
        border-radius: 16px; padding: 32px; margin-bottom: 24px;
        border: 1px solid #2d3140;
    }}
    .header h1 {{ font-size: 24px; margin-bottom: 8px; }}
    .header .subtitle {{ color: #8b949e; font-size: 14px; }}
    .device-info {{ display: flex; gap: 24px; margin-top: 16px; flex-wrap: wrap; }}
    .device-info span {{ background: #1c1f2e; padding: 6px 14px; border-radius: 8px; font-size: 13px; }}

    .card {{
        background: #1a1d27; border-radius: 12px; padding: 24px;
        margin-bottom: 16px; border: 1px solid #2d3140;
    }}
    .card h2 {{ font-size: 16px; color: #8b949e; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 0.5px; }}

    /* 存储仪表盘 */
    .gauge-container {{
        display: flex; align-items: center; gap: 32px; flex-wrap: wrap;
    }}
    .gauge {{
        width: 160px; height: 160px; border-radius: 50%;
        background: conic-gradient(
            #f85149 0% 91%,
            #2d3140 91% 100%
        );
        display: flex; align-items: center; justify-content: center;
        flex-shrink: 0;
    }}
    .gauge-inner {{
        width: 120px; height: 120px; border-radius: 50%;
        background: #1a1d27; display: flex; flex-direction: column;
        align-items: center; justify-content: center;
    }}
    .gauge-inner .pct {{ font-size: 32px; font-weight: 700; color: #f85149; }}
    .gauge-inner .label {{ font-size: 12px; color: #8b949e; }}
    .stats {{ flex: 1; min-width: 200px; }}
    .stat-row {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #2d3140; }}
    .stat-row:last-child {{ border: none; }}
    .stat-label {{ color: #8b949e; }}
    .stat-value {{ font-weight: 600; }}
    .stat-value.critical {{ color: #f85149; }}
    .stat-value.warning {{ color: #d29922; }}
    .stat-value.good {{ color: #3fb950; }}

    /* 条形图 */
    .bar-row {{
        display: flex; align-items: center; gap: 12px;
        padding: 6px 0; font-size: 13px;
    }}
    .bar-label {{
        width: 100px; text-align: right; flex-shrink: 0;
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        color: #c9d1d9;
    }}
    .bar-track {{
        flex: 1; height: 20px; background: #2d3140;
        border-radius: 10px; overflow: hidden;
    }}
    .bar-fill {{
        height: 100%; background: linear-gradient(90deg, #58a6ff, #1f6feb);
        border-radius: 10px; transition: width 0.6s ease;
    }}
    .bar-fill.app-bar {{
        background: linear-gradient(90deg, #3fb950, #238636);
    }}
    .bar-value {{
        width: 70px; text-align: right; font-variant-numeric: tabular-nums;
        color: #e1e4e8; font-weight: 500;
    }}

    /* 表格 */
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th {{ text-align: left; color: #8b949e; padding: 8px 12px; border-bottom: 1px solid #2d3140; font-weight: 500; }}
    td {{ padding: 8px 12px; border-bottom: 1px solid #21242d; }}
    .size-cell {{ color: #f0883e; font-variant-numeric: tabular-nums; }}

    /* 热点 */
    .hotspot-list {{ list-style: none; }}
    .hotspot-list li {{
        padding: 8px 0; border-bottom: 1px solid #21242d;
        font-size: 13px;
    }}
    .hotspot-size {{ color: #f0883e; font-weight: 600; margin-right: 8px; }}

    /* 文件类型分布 */
    .type-chips {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .type-chip {{
        background: #21242d; padding: 6px 14px; border-radius: 20px;
        font-size: 13px; border: 1px solid #2d3140;
    }}
    .type-chip span {{ color: #58a6ff; font-weight: 600; }}

    .footer {{ text-align: center; color: #484f58; font-size: 12px; padding: 24px 0; }}
</style>
</head>
<body>
<div class="container">

    <div class="header">
        <h1>📱 vivo 存储分析报告</h1>
        <div class="subtitle">基于 ADB 扫描生成</div>
        <div class="device-info">
            <span>📟 {data['system_info']['model']}</span>
            <span>🤖 Android {data['system_info']['android_version']} (API {data['system_info']['sdk_level']})</span>
        </div>
    </div>

    <!-- 全局概览 -->
    <div class="card">
        <h2>💾 全局存储概览</h2>
        <div class="gauge-container">
            <div class="gauge">
                <div class="gauge-inner">
                    <div class="pct">{used_pct}%</div>
                    <div class="label">已用</div>
                </div>
            </div>
            <div class="stats">
                <div class="stat-row">
                    <span class="stat-label">总空间</span>
                    <span class="stat-value">{du['size']}</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">已用</span>
                    <span class="stat-value">{du['used']}</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">可用</span>
                    <span class="stat-value">{du['available']}</span>
                </div>
                <div class="stat-row">
                    <span class="stat-label">状态</span>
                    <span class="stat-value critical">🔴 {pressure['message']}</span>
                </div>
            </div>
        </div>
    </div>

    <!-- 目录占用 -->
    <div class="card">
        <h2>📂 目录占用 TOP 10</h2>
        {dir_bars}
    </div>

    <!-- 存储热点 -->
    <div class="card">
        <h2>🔥 存储热点（>500MB）</h2>
        <ul class="hotspot-list">
            {hotspots}
        </ul>
    </div>

    <!-- 大文件 -->
    <div class="card">
        <h2>📄 大文件扫描（>100MB）</h2>
        <table>
            <thead><tr><th style="width:80px">大小</th><th>路径</th></tr></thead>
            <tbody>{large_rows}</tbody>
        </table>
    </div>

    <!-- 文件类型分布 -->
    <div class="card">
        <h2>📊 大文件类型分布</h2>
        <div class="type-chips">
            {type_chips}
        </div>
    </div>

    <!-- 应用存储 -->
    <div class="card">
        <h2>📦 应用外部存储 TOP 15</h2>
        <div style="margin-bottom:12px;font-size:12px;color:#8b949e;">
            Android 11+ 部分应用目录因 Scoped Storage 不可读 | 共扫描 {len(data.get('app_storage', []))} 个应用
        </div>
        {app_bars}
    </div>

    <!-- 路径理论 -->
    <div class="card">
        <h2>🔗 路径映射</h2>
        <table>
            <tr><td>/sdcard</td><td>→</td><td>/storage/self/primary</td></tr>
            <tr><td>/storage/self/primary</td><td>→</td><td>/storage/emulated/0</td></tr>
            <tr><td>/storage/emulated/0</td><td>→</td><td>/data/media/0 (FUSE)</td></tr>
            <tr><td>/data/data/</td><td>→</td><td>应用沙盒（需 Root）</td></tr>
        </table>
    </div>

    <div class="footer">
        由 vivo_storage_agent 生成
    </div>

</div>
</body>
</html>"""


def main():
    data, json_path = load_latest_json()
    if not data:
        return 1

    html_path = generate_html_report(data, json_path)
    print(f"📊 HTML 报告: {html_path}")
    return 0


if __name__ == '__main__':
    exit(main())

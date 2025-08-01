# utils/helpers.py
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
import base64
import os


def get_current_time():
    """获取当前时间，格式为 YYYY-MM-DD HH:MM:SS"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_date_for_display(date_str):
    """将数据库时间格式转换为显示格式 YYYY/MM/DD"""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%Y/%m/%d")
    except:
        return date_str


def format_datetime_for_display(datetime_str):
    """将数据库时间格式转换为显示格式 YYYY/MM/DD HH:MM"""
    try:
        dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%Y/%m/%d %H:%M")
    except:
        return datetime_str


def create_top_items_chart(top_items_data):
    """创建热门物品排行榜图表"""
    if not top_items_data:
        return None

    # 准备数据
    items = [item['item_name'] for item in top_items_data]
    counts = [item['count'] for item in top_items_data]

    # 创建横向柱状图
    fig = go.Figure(go.Bar(
        x=counts,
        y=items,
        orientation='h',
        marker_color='lightblue'
    ))

    fig.update_layout(
        title="热门工具/配件排行榜TOP5",
        xaxis_title="借出/领用次数",
        yaxis_title="工具/配件名称",
        height=300,
        margin=dict(l=150, r=50, t=50, b=50)
    )

    return fig


def create_tool_status_pie_chart(status_data):
    """创建工具状态饼状图"""
    if not status_data:
        return None

    # 准备数据
    labels = [item['status'] for item in status_data]
    values = [item['count'] for item in status_data]

    # 定义颜色
    colors = {'在库可用': 'green', '借出中': 'orange', '待请购': 'red', '已领用': 'blue'}
    marker_colors = [colors.get(label, 'gray') for label in labels]

    fig = go.Figure(data=[go.Pie(labels=labels, values=values, marker_colors=marker_colors)])

    fig.update_layout(
        title="工具状态分布",
        height=300,
        margin=dict(l=50, r=50, t=50, b=50)
    )

    return fig


def create_daily_outbound_line_chart(daily_data):
    """创建日借用次数折线图"""
    if not daily_data:
        return None

    # 准备数据
    dates = [item['date'] for item in daily_data]
    counts = [item['count'] for item in daily_data]

    # 格式化日期显示
    formatted_dates = [datetime.strptime(date, "%Y-%m-%d").strftime("%Y/%m/%d") for date in dates]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=formatted_dates,
        y=counts,
        mode='lines+markers',
        line=dict(color='blue', width=2),
        marker=dict(size=6)
    ))

    fig.update_layout(
        title="日借用次数统计",
        xaxis_title="日期",
        yaxis_title="借用次数",
        height=300,
        margin=dict(l=50, r=50, t=50, b=50),
        xaxis_tickangle=-45
    )

    return fig


def generate_requisition_csv(requisition_data):
    """生成请购单CSV数据"""
    if not requisition_data:
        return None

    # 创建DataFrame
    df = pd.DataFrame(requisition_data)

    # 重命名列
    df = df.rename(columns={
        'item_name': '物品名称',
        'item_type': '物品类型',
        'current_stock': '当前库存',
        'safety_stock': '安全库存',
        'needed_quantity': '需请购数量',
        'remark': '备注'
    })

    # 转换为CSV格式
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
    csv_data = csv_buffer.getvalue()
    csv_buffer.close()

    return csv_data


def validate_location_format(location):
    """验证位置格式是否正确（如 A-01-01）"""
    import re
    pattern = r'^[A-Z]-\d{2}-\d{2}$'
    return bool(re.match(pattern, location))


def validate_employee_id_format(employee_id):
    """验证工号格式是否正确（如 2507180052）"""
    import re
    pattern = r'^\d{10}$'
    return bool(re.match(pattern, employee_id))


def generate_item_template_excel():
    """生成物品导入模板Excel文件"""
    # 创建简单的模板数据
    template_data = [
        {
            '名称': '示例物品',
            '类型': '工具',
            '数量': 10,
            '安全库存': 5,
            '单价': 25.50,
            '单位': '个',
            '位置': 'A-01-01',
            '图片路径': '',  # 留空，用户填写图片文件名
            '备注': '示例备注'
        }
    ]

    df = pd.DataFrame(template_data)

    # 转换为Excel格式
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='物品导入模板')

    excel_data = excel_buffer.getvalue()
    excel_buffer.close()

    return excel_data


def get_item_types():
    """获取物品类型选项"""
    return ['工具', '配件']


def get_units():
    """获取单位选项"""
    return ['个', '件', '套', '米', '千克']


def get_departments():
    """获取部门选项"""
    return ['生产部', '维修部', '质检部', '管理部门', '技术部', '采购部']


def get_tool_status_options():
    """获取工具状态选项"""
    return ['在库可用', '借出中', '待请购', '已领用']
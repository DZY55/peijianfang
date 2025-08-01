# pages/实时数据监控台.py
import streamlit as st
import sys
import os
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_inventory_summary, get_top_items, get_tool_status_stats,
    get_daily_outbound_counts, get_all_outbound_records,
    get_all_return_records, get_all_purchase_records, get_all_items, get_pending_return_records
)
from utils.helpers import (
    create_top_items_chart, create_tool_status_pie_chart,
    create_daily_outbound_line_chart, format_datetime_for_display
)

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'admin':
    st.warning("您没有权限访问此页面！")
    st.stop()

# 页面配置
st.set_page_config(page_title="实时数据监控台", page_icon="📊", layout="wide")

# 设置页面样式 - 现代科技感蓝色主题
st.markdown("""
<style>
    /* 蓝色背景 */
    .stApp {
        background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
    }

    /* 标题样式 */
    h1 {
        color: #1976d2 !important;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
    }

    /* 指标卡片样式 */
    .metric-card {
        background: linear-gradient(145deg, #ffffff, #f5f9ff);
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 6px 20px rgba(25, 118, 210, 0.15);
        text-align: center;
        border: 1px solid #bbdefb;
        transition: all 0.3s ease;
        height: 150px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }

    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(25, 118, 210, 0.25);
        border-color: #64b5f6;
    }

    .metric-label {
        font-size: 1.1em;
        color: #424242;
        font-weight: 600;
        margin-bottom: 8px;
    }

    .metric-value {
        font-size: 2.2em;
        font-weight: 700;
        color: #1976d2;
        margin: 5px 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.05);
    }

    .metric-unit {
        font-size: 0.9em;
        color: #616161;
        font-weight: 500;
        margin-top: 5px;
    }

    /* 表格样式 */
    .dataframe {
        background-color: white !important;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
    }

    /* 标题样式 */
    h2, h3 {
        color: #1976d2 !important;
    }

    /* 图表容器 */
    .chart-container {
        background: white;
        border-radius: 15px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        margin-bottom: 20px;
        padding: 0;
        overflow: hidden;
    }

    /* 图表内容区域 */
    .chart-content {
        padding: 20px;
    }

    /* 图表标题 */
    .chart-title {
        color: white;
        background: linear-gradient(145deg, #1976d2, #2196f3);
        font-size: 1.2em;
        font-weight: 600;
        padding: 15px 20px;
        margin: 0;
        text-align: center;
    }

    /* 按钮样式 */
    .stButton>button {
        background: linear-gradient(145deg, #2196f3, #1976d2);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 600;
        box-shadow: 0 3px 10px rgba(33, 150, 243, 0.3);
    }

    .stButton>button:hover {
        background: linear-gradient(145deg, #1976d2, #1565c0);
        box-shadow: 0 5px 15px rgba(25, 118, 210, 0.4);
        transform: translateY(-2px);
    }

    /* 分割线 */
    hr {
        border-color: #90caf9;
    }

    /* 子标题 */
    h3 {
        color: #1976d2 !important;
        border-left: 4px solid #2196f3;
        padding-left: 15px;
    }
</style>
""", unsafe_allow_html=True)

# 页面标题
st.title("📊 实时数据监控台")

# 第一行：四个指标卡片
summary = get_inventory_summary()

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(
        f'''
        <div class="metric-card">
            <div class="metric-label">库存总量</div>
            <div class="metric-value">{summary["total_quantity"]}</div>
            <div class="metric-unit">个</div>
        </div>
        ''',
        unsafe_allow_html=True
    )

with col2:
    st.markdown(
        f'''
        <div class="metric-card">
            <div class="metric-label">物品种数</div>
            <div class="metric-value">{summary["item_count"]}</div>
            <div class="metric-unit">种</div>
        </div>
        ''',
        unsafe_allow_html=True
    )

with col3:
    st.markdown(
        f'''
        <div class="metric-card">
            <div class="metric-label">库存预警数</div>
            <div class="metric-value">{summary["alert_count"]}</div>
            <div class="metric-unit">个</div>
        </div>
        ''',
        unsafe_allow_html=True
    )

with col4:
    st.markdown(
        f'''
        <div class="metric-card">
            <div class="metric-label">未还工具数</div>
            <div class="metric-value">{summary["unreturned_count"]}</div>
            <div class="metric-unit">个</div>
        </div>
        ''',
        unsafe_allow_html=True
    )

# 第二行：实时动态表
st.markdown("---")
st.header("🕒 最新动态")

# 获取最新的记录
outbound_records = get_all_outbound_records()
return_records = get_all_return_records()
purchase_records = get_all_purchase_records()

# 合并所有记录并按时间排序
all_records = []

# 添加出库记录
for record in outbound_records[:10]:  # 只取最近10条
    all_records.append({
        '时间': record['outbound_time'],
        '类型': '出库',
        '员工': f"{record['employee_name']}({record['employee_id']})",
        '物品': record['item_name'],
        '数量': record['quantity'],
        '详情': f"{record['item_type']}-{record['status']}"
    })

# 添加归还记录
for record in return_records[:10]:  # 只取最近10条
    all_records.append({
        '时间': record['return_time'],
        '类型': '归还',
        '员工': f"{record['employee_name']}({record['employee_id']})",
        '物品': record['item_name'],
        '数量': record['quantity'],
        '详情': f"{record['item_type']}"
    })

# 添加新购记录
for record in purchase_records[:10]:  # 只取最近10条
    all_records.append({
        '时间': record['purchase_time'],
        '类型': '新购入库',
        '员工': '管理员',
        '物品': record['item_name'],
        '数量': record['quantity'],
        '详情': f"{record['item_type']}"
    })

# 按时间排序
all_records.sort(key=lambda x: x['时间'], reverse=True)
all_records = all_records[:15]  # 只显示最近15条

# 显示表格
if all_records:
    df = pd.DataFrame(all_records)
    df['时间'] = df['时间'].apply(format_datetime_for_display)
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("暂无动态记录")

# 第三行：三个图表
st.markdown("---")
st.header("📈 数据统计图表")

# 获取图表数据
top_items_data = get_top_items(5)
daily_outbound_data = get_daily_outbound_counts(7)


# 获取整体物品状态统计
def get_overall_item_status():
    """获取整体物品状态统计"""
    # 获取所有物品
    all_items = get_all_items()

    # 获取待归还的工具记录
    pending_tools = get_pending_return_records()
    pending_tool_names = set([item['item_name'] for item in pending_tools])

    # 统计各类状态
    in_stock_count = 0  # 在库可用
    borrowed_count = 0  # 借出中
    low_stock_count = 0  # 待请购
    used_count = 0  # 已领用

    # 统计物品状态
    if all_items:
        for item in all_items:
            # 检查是否需要请购（库存低于安全库存）
            if item['quantity'] < item['safety_stock']:
                low_stock_count += 1

            # 根据物品类型分类统计其他状态
            if item['type'] == '工具':
                if item['name'] in pending_tool_names:
                    borrowed_count += 1
                else:
                    if item['quantity'] > 0:
                        in_stock_count += 1
            else:  # 配件
                if item['quantity'] > 0:
                    in_stock_count += 1

    # 从出库记录中统计已领用的配件
    outbound_records = get_all_outbound_records()
    if outbound_records:
        for record in outbound_records:
            if record['item_type'] == '配件' and record['status'] == '已领用':
                used_count += 1

    return [
        {'status': '在库可用', 'count': in_stock_count},
        {'status': '借出中', 'count': borrowed_count},
        {'status': '待请购', 'count': low_stock_count},
        {'status': '已领用', 'count': used_count}
    ]


# 获取整体物品状态数据
tool_status_data = get_overall_item_status()

# 创建三列显示图表
chart_col1, chart_col2, chart_col3 = st.columns(3)

with chart_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    st.markdown('<div class="chart-title">🔥 热门工具/配件排行榜TOP5</div>', unsafe_allow_html=True)
    st.markdown('<div class="chart-content">', unsafe_allow_html=True)

    # 热门工具/配件排行榜
    if top_items_data and len(top_items_data) > 0:
        # 准备数据
        items = [item['item_name'] for item in top_items_data]
        counts = [item['count'] for item in top_items_data]

        # 创建横向柱状图
        fig = go.Figure(go.Bar(
            x=counts,
            y=items,
            orientation='h',
            marker=dict(
                color=counts,
                colorscale='Blues',
                showscale=False
            ),
            text=counts,
            textposition='auto',
        ))

        fig.update_layout(
            height=300,
            margin=dict(l=150, r=20, t=20, b=30),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#333333'),
            xaxis=dict(
                title="借出/领用次数",
                color='#666666'
            ),
            yaxis=dict(
                title="",
                color='#666666'
            )
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无热门物品数据")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with chart_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    st.markdown('<div class="chart-title">⚙️ 物品状态分布</div>', unsafe_allow_html=True)
    st.markdown('<div class="chart-content">', unsafe_allow_html=True)

    # 物品状态饼状图
    if tool_status_data and len(tool_status_data) > 0:
        # 过滤掉数量为0的状态
        filtered_data = [item for item in tool_status_data if item['count'] > 0]

        if len(filtered_data) > 0:
            # 准备数据
            labels = [item['status'] for item in filtered_data]
            values = [item['count'] for item in filtered_data]

            # 定义颜色
            colors = {'在库可用': '#4CAF50', '借出中': '#FF9800', '待请购': '#F44336', '已领用': '#2196F3'}
            marker_colors = [colors.get(label, '#9E9E9E') for label in labels]

            fig = go.Figure(data=[go.Pie(
                labels=labels,
                values=values,
                marker_colors=marker_colors,
                textinfo='label+percent',
                textfont=dict(size=11),
                hole=0.4
            )])

            fig.update_layout(
                height=300,
                margin=dict(l=20, r=20, t=20, b=20),
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#333333')
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("暂无物品状态数据")
    else:
        st.info("暂无物品状态数据")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with chart_col3:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    st.markdown('<div class="chart-title">📅 近7日借用趋势</div>', unsafe_allow_html=True)
    st.markdown('<div class="chart-content">', unsafe_allow_html=True)

    # 日借用次数折线图
    if daily_outbound_data and len(daily_outbound_data) > 0:
        # 准备数据
        dates = [item['date'] for item in daily_outbound_data]
        counts = [item['count'] for item in daily_outbound_data]

        # 格式化日期显示
        formatted_dates = [datetime.strptime(date, "%Y-%m-%d").strftime("%m/%d") for date in dates]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=formatted_dates,
            y=counts,
            mode='lines+markers',
            line=dict(color='#2196f3', width=3, shape='spline'),
            marker=dict(size=8, color='#1976d2'),
            fill='tonexty',
            fillcolor='rgba(33, 150, 243, 0.2)'
        ))

        fig.update_layout(
            height=300,
            margin=dict(l=50, r=20, t=20, b=50),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#333333'),
            xaxis=dict(
                title="日期",
                color='#666666',
                tickangle=0
            ),
            yaxis=dict(
                title="借用次数",
                color='#666666'
            )
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("暂无日借用数据")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# 自动刷新
st.markdown("---")
if st.button("🔄 刷新数据"):
    st.rerun()
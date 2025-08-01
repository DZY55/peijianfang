# pages/库存预警.py
import streamlit as st
import sys
import os
import pandas as pd
import csv
from io import StringIO
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_low_stock_items, add_requisition_record,
    get_all_requisition_records, clear_requisition_records,
    get_all_items, get_inventory_summary
)
from utils.helpers import generate_requisition_csv

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'admin':
    st.warning("您没有权限访问此页面！")
    st.stop()

# 页面配置
st.set_page_config(page_title="库存预警", page_icon="⚠️", layout="wide")

# 页面标题
st.markdown("<h1 style='text-align: center;'>⚠️ 库存预警</h1>", unsafe_allow_html=True)

# 获取统计数据
low_stock_items = get_low_stock_items()
all_items = get_all_items()

# 计算指标
total_low_stock = len(low_stock_items) if low_stock_items else 0

# 计算总缺货数量
total_shortage = 0
if low_stock_items:
    for item in low_stock_items:
        shortage = item['safety_stock'] - item['quantity']
        if shortage > 0:
            total_shortage += shortage

# 计算预警比例
total_items_count = len(all_items) if all_items else 1
warning_ratio = (total_low_stock / total_items_count) * 100

# 显示统计卡片
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("⚠️ 预警物品种类", total_low_stock)
with col2:
    st.metric("📦 总缺货数量", total_shortage)
with col3:
    st.metric("📈 预警比例", f"{warning_ratio:.1f}%")

# 预警物品列表
st.markdown("---")
st.markdown("### 📋 预警物品列表")

if low_stock_items:
    # 处理图片显示
    processed_low_stock_items = []
    for item in low_stock_items:
        item_copy = item.copy()
        # 安全处理图片路径字段
        image_path = item_copy.get('image_path', '')
        if image_path and os.path.exists(image_path):
            item_copy['图片'] = "有图片"
        else:
            item_copy['图片'] = "无图片"
        processed_low_stock_items.append(item_copy)

    df_low_stock = pd.DataFrame(processed_low_stock_items)
    df_low_stock = df_low_stock.rename(columns={
        'name': '物品名称',
        'type': '类型',
        'quantity': '当前库存',
        'safety_stock': '安全库存',
        'unit': '单位',
        'location': '位置',
        'remark': '备注'
    })

    # 安全处理单价字段
    if 'price' in df_low_stock.columns:
        df_low_stock = df_low_stock.rename(columns={'price': '单价'})
    else:
        df_low_stock['单价'] = 0.0

    # 添加缺货数量列
    df_low_stock["缺货数量"] = df_low_stock["安全库存"] - df_low_stock["当前库存"]
    # 重新排序列
    df_low_stock = df_low_stock[
        ["物品名称", "类型", "当前库存", "安全库存", "缺货数量", "单价", "单位", "位置", "图片", "备注"]]

    # 显示表格
    st.dataframe(df_low_stock, use_container_width=True)

    # 生成请购单按钮
    st.markdown("---")
    st.markdown("### 📄 请购单管理")

    # 检查是否已有请购单
    requisition_records = get_all_requisition_records()

    # 简化逻辑：如果有请购记录就显示查看，否则显示生成按钮
    if requisition_records and len(requisition_records) > 0:
        st.info("已生成过请购单")
        if st.button("📋 查看请购单"):
            # 处理图片显示
            processed_requisitions = []
            for item in requisition_records:
                item_copy = item.copy()
                # 获取对应物品的图片信息
                item_info = None
                try:
                    from database.db_utils import get_item_by_name

                    item_info = get_item_by_name(item_copy['item_name'])
                except:
                    pass

                if item_info:
                    image_path = item_info.get('image_path', '')
                    if image_path and os.path.exists(image_path):
                        item_copy['图片'] = "有图片"
                    else:
                        item_copy['图片'] = "无图片"
                else:
                    item_copy['图片'] = "无图片"
                processed_requisitions.append(item_copy)

            df_requisitions = pd.DataFrame(processed_requisitions)
            df_requisitions = df_requisitions.rename(columns={
                'item_name': '物品名称',
                'current_stock': '当前库存',
                'safety_stock': '安全库存',
                'needed_quantity': '请购数量',
                'remark': '备注'
            })

            # 安全处理单价字段
            for item in processed_requisitions:
                if 'price' in item:
                    df_requisitions['单价'] = [item.get('price', 0.0) for item in processed_requisitions]
                    break
            else:
                df_requisitions['单价'] = 0.0

            df_requisitions = df_requisitions[["物品名称", "当前库存", "安全库存", "请购数量", "单价", "图片", "备注"]]
            st.dataframe(df_requisitions, use_container_width=True)
    else:
        if st.button("🖨️ 生成今日请购单"):
            try:
                # 清空旧的请购记录
                clear_requisition_records()

                # 添加新的请购记录
                request_count = 0
                for item in low_stock_items:
                    needed_quantity = item['safety_stock'] - item['quantity']
                    add_requisition_record(
                        item_name=item['name'],
                        item_type=item['type'],
                        current_stock=item['quantity'],
                        safety_stock=item['safety_stock'],
                        needed_quantity=needed_quantity,
                        remark="库存预警自动生成"
                    )
                    request_count += 1

                st.success(f"已生成 {request_count} 项请购申请！")
                st.rerun()
            except Exception as e:
                st.error(f"生成请购单失败：{str(e)}")

    # 导出请购单为CSV
    if st.button("📥 导出请购单为CSV"):
        requisition_records = get_all_requisition_records()
        if requisition_records and len(requisition_records) > 0:
            csv_data = generate_requisition_csv(requisition_records)
            if csv_data:
                st.download_button(
                    label="📥 下载请购单CSV",
                    data=csv_data,
                    file_name=f'请购单_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
                    mime='text/csv'
                )
            else:
                st.error("生成CSV文件失败")
        else:
            st.warning("暂无请购记录可导出")

else:
    st.success("✅ 当前所有物品库存充足，无预警！")

    # 显示库存健康物品
    st.markdown("---")
    st.markdown("### 💚 库存健康物品")

    if all_items:
        # 过滤出库存充足的物品
        healthy_items = [item for item in all_items if item['quantity'] >= item['safety_stock']]
        if healthy_items:
            # 处理图片显示
            processed_healthy_items = []
            for item in healthy_items:
                item_copy = item.copy()
                # 安全处理图片路径字段
                image_path = item_copy.get('image_path', '')
                if image_path and os.path.exists(image_path):
                    item_copy['图片'] = "有图片"
                else:
                    item_copy['图片'] = "无图片"
                processed_healthy_items.append(item_copy)

            df_healthy = pd.DataFrame(processed_healthy_items)
            df_healthy = df_healthy.rename(columns={
                'name': '物品名称',
                'type': '类型',
                'quantity': '当前库存',
                'safety_stock': '安全库存',
                'unit': '单位',
                'location': '位置'
            })

            # 安全处理单价字段
            if 'price' in df_healthy.columns:
                df_healthy = df_healthy.rename(columns={'price': '单价'})
            else:
                df_healthy['单价'] = 0.0

            df_healthy = df_healthy[["物品名称", "类型", "当前库存", "安全库存", "单价", "单位", "位置", "图片"]]
            # 显示前10个库存充足的物品
            st.dataframe(df_healthy.head(10), use_container_width=True)
        else:
            st.info("暂无库存充足的物品")
    else:
        st.info("暂无物品数据")

# 添加自定义CSS样式
st.markdown("""
<style>
    [data-testid=stColumn] {
        padding: 10px;
    }
    .stButton > button {
        background-color: #FF9800;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        margin: 5px 0;
    }
    .stButton > button:hover {
        background-color: #F57C00;
    }
    .stMetric {
        background-color: #fff3e0;
        padding: 15px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)
# pages/归还登记_管理员.py
import streamlit as st
import sys
import os
import pandas as pd

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_pending_return_records, update_outbound_status,
    add_return_record, get_all_return_records, get_item_by_name, update_item_quantity
)
from utils.helpers import get_current_time

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'admin':
    st.warning("您没有权限访问此页面！")
    st.stop()

# 页面配置
st.set_page_config(page_title="归还登记", page_icon="📥", layout="wide")

# 页面标题
st.title("📥 归还登记（管理员）")

# 创建两部分布局
col1, col2 = st.columns([1, 2])

# 上半部分：借出记录搜索栏
with col1:
    st.header("🔍 借出记录搜索")

    with st.form("search_form"):
        search_keyword = st.text_input("搜索员工姓名或物品名称", placeholder="输入关键词")
        submitted = st.form_submit_button("搜索")

    # 获取待归还记录
    if search_keyword:
        # 根据关键词搜索待归还记录
        all_pending_records = get_pending_return_records()
        filtered_records = []
        for record in all_pending_records:
            if (search_keyword.lower() in record['employee_name'].lower() or
                    search_keyword.lower() in record['item_name'].lower()):
                filtered_records.append(record)
        pending_records = filtered_records
    else:
        pending_records = get_pending_return_records()

    if pending_records:
        st.subheader("待归还记录")

        # 显示待归还记录表格
        df_pending = pd.DataFrame(pending_records)
        df_pending = df_pending.rename(columns={
            'id': '出库ID',
            'employee_name': '员工姓名',
            'employee_id': '员工工号',
            'item_name': '物品名称',
            'item_type': '物品类型',
            'quantity': '数量',
            'outbound_time': '借出时间',
            'status': '状态',
            'remark': '备注'
        })

        # 显示表格
        st.dataframe(df_pending[['出库ID', '员工姓名', '物品名称', '数量', '借出时间']],
                     use_container_width=True, hide_index=True)

        # 归还操作
        st.markdown("---")
        st.subheader("🔄 快捷归还")
        selected_record_id = st.number_input("输入要归还的出库记录ID", min_value=1)

        if st.button("归还"):
            if selected_record_id:
                # 查找对应的记录
                selected_record = None
                for record in pending_records:
                    if record['id'] == selected_record_id:
                        selected_record = record
                        break

                if selected_record:
                    # 执行归还操作
                    try:
                        # 更新出库记录状态
                        update_outbound_status(selected_record_id, "已归还")

                        # 添加归还记录
                        return_time = get_current_time()
                        add_return_record(
                            employee_name=selected_record['employee_name'],
                            employee_id=selected_record['employee_id'],
                            item_name=selected_record['item_name'],
                            item_type=selected_record['item_type'],
                            quantity=selected_record['quantity'],
                            outbound_id=selected_record_id,
                            return_time=return_time,
                            remark="管理员登记归还"
                        )

                        # 归还物品，增加库存
                        item_info = get_item_by_name(selected_record['item_name'])
                        if item_info:
                            new_quantity = item_info['quantity'] + selected_record['quantity']
                            update_item_quantity(item_info['id'], new_quantity)

                        st.success(f"物品 '{selected_record['item_name']}' 归还成功！")
                        st.rerun()
                    except Exception as e:
                        st.error(f"归还失败：{str(e)}")
                else:
                    st.error("未找到对应的出库记录")
            else:
                st.warning("请输入出库记录ID")
    else:
        st.info("暂无待归还记录")

# 下半部分：归还记录表
with col2:
    st.header("📋 归还记录表")

    # 获取所有归还记录
    return_records = get_all_return_records()

    if return_records:
        # 转换数据格式
        df_returns = pd.DataFrame(return_records)
        df_returns = df_returns.rename(columns={
            'id': '归还ID',
            'employee_name': '员工姓名',
            'employee_id': '员工工号',
            'item_name': '物品名称',
            'item_type': '物品类型',
            'quantity': '数量',
            'outbound_id': '对应出库ID',
            'return_time': '归还时间',
            'remark': '备注'
        })

        # 显示表格
        st.dataframe(df_returns[['归还ID', '员工姓名', '物品名称', '数量', '归还时间', '对应出库ID']],
                     use_container_width=True, hide_index=True)
    else:
        st.info("暂无归还记录")

# 刷新按钮
st.markdown("---")
if st.button("🔄 刷新记录"):
    st.rerun()
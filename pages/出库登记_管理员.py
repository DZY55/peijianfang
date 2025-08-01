# pages/出库登记_管理员.py
import streamlit as st
import sys
import os
import pandas as pd
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_all_items, add_outbound_record, get_all_outbound_records,
    update_item_quantity, get_item_by_name, get_all_employees
)
from utils.helpers import get_current_time, get_item_types

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'admin':
    st.warning("您没有权限访问此页面！")
    st.stop()

# 页面配置
st.set_page_config(page_title="出库登记", page_icon="📤", layout="wide")

# 页面标题
st.title("📤 出库登记（管理员）")

# 创建两部分布局
col1, col2 = st.columns([1, 2])

# 上半部分：出库登记栏
with col1:
    st.header("📝 出库登记")

    # 显示操作结果提示（放在表单上方）
    if 'outbound_success' in st.session_state and st.session_state.outbound_success:
        success_placeholder = st.empty()
        success_placeholder.success(st.session_state.outbound_message)
        time.sleep(2)
        success_placeholder.empty()
        del st.session_state.outbound_success
        del st.session_state.outbound_message
        st.rerun()

    with st.form("outbound_form"):
        # 获取所有员工信息用于下拉选择
        all_employees = get_all_employees()
        employee_options = [""] + [f"{emp['employee_name']} ({emp['employee_id']})" for emp in all_employees]

        # 员工选择
        selected_employee = st.selectbox("选择员工*", options=employee_options, key="employee_select")

        # 根据选择的员工自动填充姓名和工号
        employee_name = ""
        employee_id = ""
        if selected_employee and selected_employee != "":
            # 解析员工信息
            employee_name = selected_employee.split(' (')[0]
            employee_id = selected_employee.split(' (')[1].rstrip(')')

        # 显示员工信息（只读）
        col_emp1, col_emp2 = st.columns(2)
        with col_emp1:
            st.text_input("员工姓名", value=employee_name, key="emp_name_display", disabled=True)
        with col_emp2:
            st.text_input("员工工号", value=employee_id, key="emp_id_display", disabled=True)

        # 物品信息
        # 获取所有物品名称用于下拉选择
        all_items = get_all_items()
        item_options = [""] + [item['name'] for item in all_items] if all_items else [""]

        selected_item = st.selectbox("选择物品*", options=item_options, key="item_select")

        quantity = st.number_input("数量*", min_value=1, value=1)

        # 备注
        remark = st.text_area("备注")

        # 获取选中物品的类型和图片
        item_type = "工具"
        item_image_path = ""
        if all_items and selected_item and selected_item != "":
            for item in all_items:
                if item['name'] == selected_item:
                    item_type = item['type']
                    item_image_path = item.get('image_path', '')  # 安全获取图片路径
                    break

        # 显示物品类型和图片（关键修改：在选择时立即显示）
        if selected_item and selected_item != "":
            st.info(f"物品类型：{item_type}")
            # 显示物品图片（如果有）
            if item_image_path and os.path.exists(item_image_path):
                try:
                    st.image(item_image_path, caption=selected_item, width=150)
                except Exception as e:
                    st.warning(f"图片显示失败: {str(e)}")

        # 确定状态
        if item_type == "工具":
            status = "未归还"
        else:  # 配件
            status = "已领用"

        submitted = st.form_submit_button("登记出库")

        if submitted:
            # 验证必填字段
            if not selected_employee or selected_employee == "":
                st.error("请选择员工！")
            elif not selected_item or selected_item == "":
                st.error("请选择物品！")
            else:
                # 获取当前时间
                outbound_time = get_current_time()

                # 检查库存是否充足
                item_info = get_item_by_name(selected_item)
                if item_info and item_info['quantity'] < quantity:
                    st.error(f"库存不足！当前库存：{item_info['quantity']}，需借出：{quantity}")
                else:
                    # 添加出库记录
                    try:
                        add_outbound_record(
                            employee_name=employee_name,
                            employee_id=employee_id,
                            item_name=selected_item,
                            item_type=item_type,
                            quantity=quantity,
                            outbound_time=outbound_time,
                            status=status,
                            remark=remark
                        )

                        # 更新物品库存（减少）
                        if item_info:
                            new_quantity = item_info['quantity'] - quantity
                            update_item_quantity(item_info['id'], new_quantity)

                        # 设置成功消息到session state
                        st.session_state.outbound_success = True
                        st.session_state.outbound_message = f"✅ 出库登记成功！{selected_item} x {quantity}"
                        st.rerun()

                    except Exception as e:
                        st.error(f"出库登记失败：{str(e)}")

# 下半部分：出库记录表
with col2:
    st.header("📋 出库记录表")

    # 获取所有出库记录
    records = get_all_outbound_records()

    if records:
        # 转换数据格式
        df = pd.DataFrame(records)
        df = df.rename(columns={
            'id': 'ID',
            'employee_name': '员工姓名',
            'employee_id': '员工工号',
            'item_name': '物品名称',
            'item_type': '物品类型',
            'quantity': '数量',
            'outbound_time': '登记时间',
            'status': '状态',
            'remark': '备注'
        })

        # 显示表格
        st.dataframe(df[['ID', '员工姓名', '员工工号', '物品名称', '物品类型', '数量', '登记时间', '状态', '备注']],
                     use_container_width=True, hide_index=True)
    else:
        st.info("暂无出库记录")

# 刷新按钮
st.markdown("---")
if st.button("🔄 刷新记录"):
    st.rerun()
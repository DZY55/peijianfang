# pages/归还登记_用户.py
import streamlit as st
import sys
import os
import pandas as pd

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_pending_return_records, update_outbound_status,
    add_return_record, get_item_by_name, update_item_quantity
)
from utils.helpers import get_current_time

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'user':
    st.warning("此页面仅普通用户可访问！")
    st.stop()

# 页面配置
st.set_page_config(page_title="归还登记", page_icon="📥", layout="wide")

# 页面标题
st.title("📥 归还登记（用户）")

# 获取当前用户信息
current_user = st.session_state.user_info

# 页面说明
st.info(f"👋 {current_user['employee_name']}，您好！在这里您可以归还您借出的工具。")

# 获取当前用户的待归还记录
pending_records = get_pending_return_records(current_user['employee_id'])

# 显示待归还记录表
st.header("📋 我的待归还记录")

if pending_records:
    # 转换数据格式
    df_pending = pd.DataFrame(pending_records)
    df_pending = df_pending.rename(columns={
        'id': '出库ID',
        'item_name': '物品名称',
        'item_type': '物品类型',
        'quantity': '数量',
        'outbound_time': '借出时间',
        'status': '状态',
        'remark': '备注'
    })

    # 显示表格
    st.dataframe(df_pending[['出库ID', '物品名称', '数量', '借出时间']],
                 use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("🔄 归还操作")

    # 归还操作
    selected_record_id = st.number_input("输入要归还的出库记录ID", min_value=1,
                                         max_value=max([record['id'] for record in pending_records]))

    if st.button("确认归还"):
        if selected_record_id:
            # 查找对应的记录
            selected_record = None
            for record in pending_records:
                if record['id'] == selected_record_id:
                    selected_record = record
                    break

            if selected_record:
                # 验证是否是当前用户的记录
                if selected_record['employee_id'] == current_user['employee_id']:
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
                            remark="用户自助归还"
                        )

                        # 归还物品，增加库存
                        item_info = get_item_by_name(selected_record['item_name'])
                        if item_info:
                            new_quantity = item_info['quantity'] + selected_record['quantity']
                            update_item_quantity(item_info['id'], new_quantity)

                        st.success(f"物品 '{selected_record['item_name']}' 归还成功！感谢您的及时归还。")
                        st.rerun()
                    except Exception as e:
                        st.error(f"归还失败：{str(e)}")
                else:
                    st.error("您只能归还自己的物品！")
            else:
                st.error("未找到对应的出库记录")
        else:
            st.warning("请输入出库记录ID")
else:
    st.success("✅ 恭喜！您当前没有需要归还的工具。")

# 页面说明
st.markdown("---")
st.info("💡 **使用说明**：\n"
        "- 此页面仅显示您个人借出且尚未归还的工具\n"
        "- 请输入要归还的出库记录ID，然后点击'确认归还'\n"
        "- 归还后，物品库存将自动增加\n"
        "- 配件类物品无需归还，仅工具类物品需要归还")
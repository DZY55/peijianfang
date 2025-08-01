# pages/出库登记_用户.py
import streamlit as st
import sys
import os
import pandas as pd
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_all_items, add_outbound_record, get_user_outbound_records,
    update_item_quantity, get_item_by_name, search_items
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
st.set_page_config(page_title="出库登记", page_icon="📤", layout="wide")

# 页面标题
st.title("📤 出库登记（用户）")

# 获取当前用户信息
current_user = st.session_state.user_info

# 创建标签页
tab1, tab2 = st.tabs(["出库登记", "物品查询"])

# 标签页1：出库登记
with tab1:
    # 创建两列布局
    col1, col2 = st.columns([1, 2])

    # 左侧：出库登记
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
            # 员工信息（从登录信息获取，不可修改）
            st.info(f"员工姓名：{current_user['employee_name']}")
            st.info(f"员工工号：{current_user['employee_id']}")
            st.info(f"所属部门：{current_user['department']}")

            # 物品选择
            # 获取所有物品名称用于下拉选择
            all_items = get_all_items()
            item_options = [""] + [item['name'] for item in all_items] if all_items else [""]
            selected_item = st.selectbox("选择物品*", options=item_options, key="item_select")

            quantity = st.number_input("数量*", min_value=1, value=1)

            # 获取选中物品的类型和图片
            item_type = "工具"
            item_image_path = ""
            if all_items and selected_item and selected_item != "":
                for item in all_items:
                    if item['name'] == selected_item:
                        item_type = item['type']
                        item_image_path = item.get('image_path', '')  # 安全获取图片路径
                        break

            # 显示物品类型和图片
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

            # 备注
            remark = st.text_area("备注")

            submitted = st.form_submit_button("登记出库")

            if submitted:
                # 验证必填字段
                if not selected_item or selected_item == "":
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
                                employee_name=current_user['employee_name'],
                                employee_id=current_user['employee_id'],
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

    # 右侧：我的出库记录
    with col2:
        st.header("📋 我的出库记录")

        # 获取当前用户的出库记录
        user_records = get_user_outbound_records(current_user['employee_id'])

        if user_records:
            # 转换数据格式
            df = pd.DataFrame(user_records)
            df = df.rename(columns={
                'item_name': '物品名称',
                'item_type': '物品类型',
                'quantity': '数量',
                'outbound_time': '登记时间',
                'status': '状态',
                'remark': '备注'
            })

            # 显示表格
            st.dataframe(df[['物品名称', '物品类型', '数量', '登记时间', '状态', '备注']],
                         use_container_width=True, hide_index=True)
        else:
            st.info("您暂无出库记录")

# 标签页2：物品查询（移植系统管理员的搜索功能）
with tab2:
    st.header("🔍 物品查询")

    # 实现联想搜索功能
    search_keyword = st.text_input("请输入物品名称关键词", placeholder="输入部分或完整物品名称", key="search_input")

    # 动态更新搜索结果
    if search_keyword and len(search_keyword) >= 1:  # 当输入至少1个字符时显示建议
        search_results = search_items(search_keyword)

        # 显示搜索建议列表
        selected_item = st.selectbox(
            "选择物品",
            options=[f"{item['name']} - {item['type']} ({item['quantity']}个)" for item in search_results],
            format_func=lambda x: x,
            key="selected_item"
        )

        # 如果选择了物品，显示物品详情（包含图片）
        if selected_item:
            item_name = selected_item.split(' - ')[0]
            selected_item_data = next((item for item in search_results if item['name'] == item_name), None)
            if selected_item_data:
                st.markdown("---")
                st.markdown("### 🎯 物品详情")
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**物品名称:** {selected_item_data['name']}")
                    st.markdown(f"**物品类型:** {selected_item_data['type']}")
                    st.markdown(f"**当前库存:** {selected_item_data['quantity']}")
                    st.markdown(f"**安全库存:** {selected_item_data['safety_stock']}")
                    # 安全处理单价字段
                    price = selected_item_data.get('price', 0.0)
                    st.markdown(f"**单价:** ¥{price:.2f}")
                with col2:
                    st.markdown(f"**单位:** {selected_item_data['unit']}")
                    st.markdown(f"**存放位置:** {selected_item_data['location']}")
                    st.markdown(f"**备注:** {selected_item_data['remark']}")

                    # 安全处理图片字段
                    image_path = selected_item_data.get('image_path', '')
                    if image_path and os.path.exists(image_path):
                        try:
                            st.image(image_path, caption=selected_item_data['name'], width=400)
                        except Exception as e:
                            st.info(f"图片无法显示: {str(e)}")
                    else:
                        st.info("暂无图片")

                # 清除选择按钮
                if st.button("清除选择"):
                    st.session_state.selected_item = None
                    st.rerun()

        # 显示完整的搜索结果表格
        if search_results:
            st.markdown("---")
            st.markdown("### 📊 搜索结果")
            df_search = pd.DataFrame(search_results)
            df_search = df_search.rename(columns={
                'name': '名称',
                'type': '类型',
                'quantity': '当前库存',
                'safety_stock': '安全库存',
                'unit': '单位',
                'location': '位置',
                'remark': '备注'
            })

            # 安全处理单价字段
            if 'price' in df_search.columns:
                df_search = df_search.rename(columns={'price': '单价'})
            else:
                df_search['单价'] = 0.0

            # 安全处理图片字段
            processed_search_results = []
            for item in search_results:
                item_copy = item.copy()
                # 安全处理图片路径字段
                image_path = item_copy.get('image_path', '')
                if image_path and os.path.exists(image_path):
                    item_copy['图片'] = "有图片"
                else:
                    item_copy['图片'] = "无图片"
                processed_search_results.append(item_copy)

            df_search_processed = pd.DataFrame(processed_search_results)
            df_search_processed = df_search_processed.rename(columns={
                'name': '名称',
                'type': '类型',
                'quantity': '当前库存',
                'safety_stock': '安全库存',
                'unit': '单位',
                'location': '位置',
                'remark': '备注'
            })

            # 安全处理单价字段
            if 'price' in df_search_processed.columns:
                df_search_processed = df_search_processed.rename(columns={'price': '单价'})
            else:
                df_search_processed['单价'] = 0.0

            # 显示表格
            st.dataframe(
                df_search_processed[['名称', '类型', '当前库存', '安全库存', '单价', '单位', '位置', '图片', '备注']],
                use_container_width=True, hide_index=True)
        else:
            st.info("未找到匹配的物品")
    else:
        # 显示所有物品信息表（不包含添加和删除功能）
        st.markdown("### 📦 所有物品信息")

        # 获取所有物品
        items = get_all_items()
        if items:
            # 处理图片显示
            processed_items = []
            for item in items:
                item_copy = item.copy()
                # 安全处理图片路径字段
                image_path = item_copy.get('image_path', '')
                if image_path and os.path.exists(image_path):
                    item_copy['图片'] = "有图片"
                else:
                    item_copy['图片'] = "无图片"
                processed_items.append(item_copy)

            df = pd.DataFrame(processed_items)
            df = df.rename(columns={
                'name': '名称',
                'type': '类型',
                'quantity': '数量',
                'safety_stock': '安全库存',
                'unit': '单位',
                'location': '位置',
                'remark': '备注'
            })

            # 安全处理单价字段
            if 'price' in df.columns:
                df = df.rename(columns={'price': '单价'})
            else:
                df['单价'] = 0.0

            # 显示物品表格（不显示ID列，无添加删除功能）
            st.dataframe(df[['名称', '类型', '数量', '安全库存', '单价', '单位', '位置', '图片', '备注']],
                         use_container_width=True, hide_index=True)
        else:
            st.info("暂无物品信息")

# 刷新按钮
st.markdown("---")
if st.button("🔄 刷新记录"):
    st.rerun()
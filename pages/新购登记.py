# pages/新购登记.py
import streamlit as st
import sys
import os
import pandas as pd
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_all_items, add_purchase_record, get_all_purchase_records,
    add_item, update_item_quantity, get_item_by_name, get_all_employees,
    add_purchase_association, get_purchase_association, get_all_purchase_associations,
    get_purchase_record_by_id
)
from utils.helpers import (
    get_current_time, get_item_types, get_units, validate_location_format,
    generate_item_template_excel
)
from utils.auth import register_user, hash_password

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 检查用户权限
if st.session_state.user_info['role'] != 'admin':
    st.warning("您没有权限访问此页面！")
    st.stop()

# 确保images目录存在
os.makedirs("images", exist_ok=True)

# 页面配置
st.set_page_config(page_title="新购登记", page_icon="➕", layout="wide")

# 页面标题
st.title("➕ 新购登记")

# 创建上下两部分布局
# 上半部分：新购登记功能
st.header("📝 新购登记")

with st.form("purchase_form"):
    # 创建三列布局
    col1, col2, col3 = st.columns(3)

    # 第一列：请购人和供应商信息
    with col1:
        st.subheader("👤 请购信息")

        # 获取所有员工信息用于请购人选择
        all_employees = get_all_employees()
        employee_options = [""] + [f"{emp['employee_name']} ({emp['employee_id']})" for emp in all_employees]

        # 请购人选择
        selected_requester = st.selectbox("请购人*", options=employee_options, key="requester_select")

        # 根据选择的请购人自动填充姓名和工号
        requester_name = ""
        requester_id = ""
        if selected_requester and selected_requester != "":
            # 解析请购人信息
            requester_name = selected_requester.split(' (')[0]
            requester_id = selected_requester.split(' (')[1].rstrip(')')

        # 显示请购人信息（只读）
        st.text_input("请购人姓名", value=requester_name, key="req_name_display", disabled=True)
        st.text_input("请购人工号", value=requester_id, key="req_id_display", disabled=True)

        # 供应商信息
        supplier = st.text_input("供应商*", placeholder="请输入供应商名称")

        # 显示请购人和供应商信息
        if selected_requester and selected_requester != "":
            st.info(f"请购人：{requester_name}({requester_id})")
        if supplier and supplier != "":
            st.info(f"供应商：{supplier}")

    # 第二列：物品信息
    with col2:
        st.subheader("📦 物品信息")

        name = st.text_input("物品名称*")
        item_type = st.selectbox("类型*", get_item_types())
        quantity = st.number_input("入库数量*", min_value=1, value=1)
        safety_stock = st.number_input("安全库存*", min_value=0, value=0)
        price = st.number_input("单价", min_value=0.0, value=0.0, step=0.01)

    # 第三列：位置和其他信息
    with col3:
        unit = st.selectbox("单位*", get_units())
        location = st.text_input("位置*", placeholder="格式：A-01-01")
        remark = st.text_area("备注")
        uploaded_image = st.file_uploader("上传物品图片", type=['jpg', 'jpeg', 'png', 'gif'])
        image_path = ""
        if uploaded_image is not None:
            # 保存图片到指定目录
            images_dir = "images"
            os.makedirs(images_dir, exist_ok=True)
            # 清理文件名
            clean_filename = "".join(
                c for c in uploaded_image.name if c.isalnum() or c in (' ', '-', '_', '.')).rstrip()
            if not clean_filename:
                import time

                clean_filename = f"image_{int(time.time())}.jpg"

            image_path = os.path.join(images_dir, clean_filename)

            # 如果文件已存在，添加序号
            counter = 1
            original_path = image_path
            while os.path.exists(image_path):
                name_part, ext_part = os.path.splitext(original_path)
                image_path = f"{name_part}_{counter}{ext_part}"
                counter += 1

            # 保存文件
            with open(image_path, "wb") as f:
                f.write(uploaded_image.getbuffer())
            st.success("图片上传成功！")

    # 提交按钮
    submitted = st.form_submit_button("登记入库")

    if submitted:
        # 验证必填字段
        if not selected_requester or selected_requester == "":
            st.error("请选择请购人！")
        elif not supplier or supplier == "":
            st.error("请输入供应商！")
        elif not name or name == "":
            st.error("请输入物品名称！")
        elif not location or location == "":
            st.error("请输入位置！")
        elif not validate_location_format(location):
            st.error("位置格式不正确，请使用格式如：A-01-01")
        else:
            # 获取当前时间
            purchase_time = get_current_time()

            # 添加新购记录和物品
            try:
                # 先检查物品是否已存在
                existing_item = get_item_by_name(name)

                if existing_item:
                    # 物品已存在，更新库存
                    new_quantity = existing_item['quantity'] + quantity
                    update_item_quantity(existing_item['id'], new_quantity)
                    st.info(f"物品 '{name}' 已存在，库存已更新至 {new_quantity} 个")
                else:
                    # 物品不存在，添加新物品（包含图片）
                    add_item(
                        name=name,
                        item_type=item_type,
                        quantity=quantity,
                        safety_stock=safety_stock,
                        unit=unit,
                        location=location,
                        remark=remark,
                        price=price,
                        image_path=image_path
                    )
                    st.success(f"新物品 '{name}' 添加成功！初始库存 {quantity} 个")

                # 添加新购入库记录（备注保持用户输入的内容）
                purchase_record_id = add_purchase_record(
                    item_name=name,
                    item_type=item_type,
                    quantity=quantity,
                    purchase_time=purchase_time,
                    remark=remark  # 只保存用户输入的备注
                )

                # 添加新购记录关联信息（请购人和供应商）
                if purchase_record_id:
                    add_purchase_association(
                        purchase_record_id=purchase_record_id,
                        requester_name=requester_name,
                        requester_id=requester_id,
                        supplier=supplier
                    )

                st.success(f"✅ 新购登记成功！{name} x {quantity}")
                st.rerun()

            except Exception as e:
                st.error(f"新购登记失败：{str(e)}")

# 下半部分：新购登记记录表
st.markdown("---")
st.header("📋 新购登记记录表")

# 获取所有新购记录
purchase_records = get_all_purchase_records()

if purchase_records:
    # 处理记录数据，添加请购人、供应商、位置、单价和总价信息
    processed_records = []
    for record in purchase_records:
        record_copy = record.copy()

        # 从数据库中获取物品的单价和位置信息
        item_info = get_item_by_name(record['item_name'])
        if item_info:
            price = item_info.get('price', 0.0)
            location = item_info.get('location', '')
            record_copy['price'] = price
            record_copy['location'] = location
            # 计算总价
            record_copy['total_price'] = price * record['quantity']
        else:
            record_copy['price'] = 0.0
            record_copy['location'] = ''
            record_copy['total_price'] = 0.0

        # 从关联表中获取请购人和供应商信息
        association_info = get_purchase_association(record['id'])
        if association_info:
            record_copy['requester'] = f"{association_info['requester_name']}({association_info['requester_id']})"
            record_copy['supplier'] = association_info['supplier']
        else:
            record_copy['requester'] = "未知"
            record_copy['supplier'] = "未知"

        processed_records.append(record_copy)

    # 转换数据格式
    df_purchases = pd.DataFrame(processed_records)
    df_purchases = df_purchases.rename(columns={
        'id': '入库ID',
        'item_name': '物品名称',
        'item_type': '物品类型',
        'quantity': '数量',
        'purchase_time': '入库时间',
        'remark': '备注',
        'price': '单价',
        'location': '位置',
        'requester': '请购人',
        'supplier': '供应商',
        'total_price': '总价'
    })

    # 显示表格（增加位置、单价、请购人、供应商、总价五列）
    st.dataframe(df_purchases[
                     ['入库ID', '物品名称', '物品类型', '数量', '单价', '总价', '位置', '请购人', '供应商', '入库时间',
                      '备注']],
                 use_container_width=True, hide_index=True)
else:
    st.info("暂无新购登记记录")

# 刷新按钮
st.markdown("---")
if st.button("🔄 刷新记录"):
    st.rerun()

# 页面说明
st.markdown("---")
st.info("💡 **使用说明**：\n"
        "- 请购人：选择发起此次采购的员工\n"
        "- 供应商：填写提供物品的供应商名称\n"
        "- 物品信息：填写新购物品的详细信息\n"
        "- 图片上传：可为新购物品上传图片\n"
        "- 如果物品已存在，系统会自动更新库存\n"
        "- 如果物品不存在，系统会自动添加为新物品\n"
        "- 所有新购记录都会保存到新购登记记录表中")
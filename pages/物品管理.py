# pages/物品管理.py
import streamlit as st
import sys
import os
import pandas as pd
from io import BytesIO
import base64
import zipfile
import shutil
import time

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    get_all_items, search_items, add_item, delete_item, get_item_by_id, update_item_image, execute_update
)
from utils.helpers import (
    get_item_types, get_units, validate_location_format, generate_item_template_excel
)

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
st.set_page_config(page_title="物品管理", page_icon="📦", layout="wide")

# 页面标题
st.title("📦 物品管理")

# 创建标签页
tab1, tab2, tab3, tab4 = st.tabs(["物品搜索", "物品信息表", "Excel导入", "图片管理"])

# 标签页1：物品搜索
with tab1:
    st.header("🔍 物品搜索")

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
                st.markdown("### 🎯 已选择物品详情")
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
    else:
        st.info("请输入物品名称关键词进行搜索")

# 标签页2：物品信息表
with tab2:
    st.header("📋 物品信息表")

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
            'id': 'ID',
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

        # 显示物品表格（包含图片列）
        columns_to_show = ['ID', '名称', '类型', '数量', '安全库存', '单价', '单位', '位置', '图片', '备注']
        st.dataframe(df[columns_to_show], use_container_width=True, hide_index=True)
    else:
        st.info("暂无物品信息")

    st.markdown("---")
    st.subheader("➕ 添加新物品")

    # 添加新物品表单
    with st.form("add_item_form"):
        col1, col2, col3 = st.columns(3)

        with col1:
            name = st.text_input("物品名称*")
            item_type = st.selectbox("类型*", get_item_types())
            quantity = st.number_input("数量*", min_value=0, value=0)
            price = st.number_input("单价", min_value=0.0, value=0.0, step=0.01)

        with col2:
            safety_stock = st.number_input("安全库存*", min_value=0, value=0)
            unit = st.selectbox("单位*", get_units())
            location = st.text_input("位置*", placeholder="格式：A-01-01")

        with col3:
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

        submitted = st.form_submit_button("添加物品")

        if submitted:
            # 验证必填字段
            if not name:
                st.error("请输入物品名称")
            elif not location:
                st.error("请输入位置")
            elif not validate_location_format(location):
                st.error("位置格式不正确，请使用格式如：A-01-01")
            else:
                # 添加物品到数据库
                try:
                    add_item(name, item_type, quantity, safety_stock, unit, location, remark, price, image_path)
                    st.success(f"物品 '{name}' 添加成功！")
                    st.rerun()
                except Exception as e:
                    st.error(f"添加物品失败：{str(e)}")

    st.markdown("---")
    st.subheader("🗑️ 删除物品")

    # 删除物品 - 使用物品名称选择
    if items:
        # 创建物品名称列表（包含ID信息以便删除），添加默认空选项
        item_options = ["请选择要删除的物品"] + [f"{item['name']} (ID: {item['id']})" for item in items]

        # 使用selectbox选择要删除的物品
        selected_item_for_deletion = st.selectbox(
            "选择要删除的物品",
            options=item_options,
            key="delete_item_select"
        )

        # 解析选中的物品ID
        if selected_item_for_deletion and selected_item_for_deletion != "请选择要删除的物品":
            # 从选项中提取ID
            import re

            match = re.search(r'ID: (\d+)', selected_item_for_deletion)
            if match:
                delete_id = int(match.group(1))
                delete_item_name = selected_item_for_deletion.split(' (ID:')[0]

                st.info(f"选中物品：{delete_item_name}")

                if st.button("确认删除物品"):
                    try:
                        delete_item(delete_id)
                        st.success(f"物品 '{delete_item_name}' (ID: {delete_id}) 删除成功！")
                        st.rerun()
                    except Exception as e:
                        st.error(f"删除物品失败：{str(e)}")
            else:
                st.warning("请选择要删除的物品")
        else:
            st.info("请选择要删除的物品")
    else:
        st.info("暂无物品可删除")

# 标签页3：Excel导入
with tab3:
    st.header("📥 Excel导入")

    st.info("您可以下载模板文件，填写物品信息后上传导入")
    st.warning("💡 注意：可以同时上传Excel文件和图片压缩包进行批量导入")

    # 下载模板
    if st.button("📥 下载导入模板"):
        template_data = generate_item_template_excel()
        if template_data:
            st.download_button(
                label="下载Excel模板",
                data=template_data,
                file_name="物品导入模板.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            st.error("生成模板失败")

    st.markdown("---")
    st.subheader("📤 上传文件")

    # 控制导入状态
    if 'import_completed' not in st.session_state:
        st.session_state.import_completed = False

    col1, col2 = st.columns(2)

    with col1:
        uploaded_file = st.file_uploader("选择Excel文件", type=['xlsx', 'xls'])

    with col2:
        st.info("上传图片压缩包（可选）")
        st.write("将所有物品图片打包成zip文件上传")
        st.write("文件名需与Excel中'图片路径'列的文件名一致")
        uploaded_images_zip = st.file_uploader("选择图片压缩包", type=['zip'])

    # 显示上传的文件信息
    if uploaded_file is not None:
        st.success(f"✅ 已上传Excel文件: {uploaded_file.name}")

    if uploaded_images_zip is not None:
        st.success(f"✅ 已上传图片压缩包: {uploaded_images_zip.name}")

        # 显示压缩包中的文件列表
        try:
            with zipfile.ZipFile(uploaded_images_zip, 'r') as zip_ref:
                file_list = zip_ref.namelist()
                if len(file_list) > 0:
                    st.info(f"压缩包包含 {len(file_list)} 个文件:")
                    # 只显示前10个文件，避免列表过长
                    display_files = file_list[:10]
                    for file in display_files:
                        st.write(f"  • {file}")
                    if len(file_list) > 10:
                        st.write(f"  ... 还有 {len(file_list) - 10} 个文件")
        except Exception as e:
            st.error(f"无法读取压缩包: {str(e)}")

    if uploaded_file is not None:
        try:
            # 读取Excel文件
            df = pd.read_excel(uploaded_file)
            st.write("预览上传的数据：")
            st.dataframe(df, use_container_width=True)

            # 只有在导入未完成时才显示导入按钮
            if not st.session_state.import_completed:
                if st.button("确认导入"):
                    with st.spinner("正在导入数据..."):
                        # 处理图片压缩包（如果有的话）
                        extracted_images = {}  # 存储解压后的图片路径
                        temp_dir = "temp_extracted_images"

                        if uploaded_images_zip is not None:
                            try:
                                # 清理旧的临时目录
                                if os.path.exists(temp_dir):
                                    shutil.rmtree(temp_dir)
                                os.makedirs(temp_dir, exist_ok=True)

                                # 解压图片到临时目录
                                with zipfile.ZipFile(uploaded_images_zip, 'r') as zip_ref:
                                    zip_ref.extractall(temp_dir)

                                # 收集所有解压的图片文件
                                for root, dirs, files in os.walk(temp_dir):
                                    for file in files:
                                        file_path = os.path.join(root, file)
                                        # 使用相对路径作为键，便于匹配
                                        relative_path = os.path.relpath(file_path, temp_dir)
                                        extracted_images[file] = file_path
                                        extracted_images[relative_path] = file_path

                                st.success(f"✅ 成功解压 {len(extracted_images)} 个文件")

                            except Exception as e:
                                st.error(f"处理图片压缩包失败: {str(e)}")
                                extracted_images = {}

                        # 处理导入数据
                        success_count = 0
                        error_count = 0
                        error_details = []

                        for index, row in df.iterrows():
                            try:
                                excel_row = index + 2

                                # 基本验证
                                if pd.isna(row.get('名称')) or pd.isna(row.get('类型')) or pd.isna(row.get('位置')):
                                    error_count += 1
                                    error_details.append(f"第{excel_row}行：必要字段缺失")
                                    continue

                                # 获取数据
                                name = str(row.get('名称', '')).strip()
                                item_type = str(row.get('类型', '工具')).strip()
                                quantity = int(row.get('数量', 0)) if not pd.isna(row.get('数量')) else 0
                                safety_stock = int(row.get('安全库存', 0)) if not pd.isna(row.get('安全库存')) else 0
                                unit = str(row.get('单位', '个')).strip()
                                location = str(row.get('位置', '')).strip()
                                remark = str(row.get('备注', '')).strip() if not pd.isna(row.get('备注')) else ''
                                price = float(row.get('单价', 0.0)) if not pd.isna(row.get('单价')) else 0.0
                                image_filename = str(row.get('图片路径', '')).strip() if not pd.isna(
                                    row.get('图片路径')) else ''

                                # 验证必填字段
                                if not name or not location:
                                    error_count += 1
                                    error_details.append(f"第{excel_row}行：名称或位置为空")
                                    continue

                                # 验证位置格式
                                if not validate_location_format(location):
                                    error_count += 1
                                    error_details.append(f"第{excel_row}行：位置格式错误")
                                    continue

                                # 处理图片
                                image_path = ""
                                if image_filename and (image_filename in extracted_images or os.path.basename(
                                        image_filename) in extracted_images):
                                    # 查找图片文件
                                    source_path = None
                                    if image_filename in extracted_images:
                                        source_path = extracted_images[image_filename]
                                    elif os.path.basename(image_filename) in extracted_images:
                                        source_path = extracted_images[os.path.basename(image_filename)]

                                    if source_path and os.path.exists(source_path):
                                        # 复制图片到正式目录
                                        images_dir = "images"
                                        os.makedirs(images_dir, exist_ok=True)

                                        # 生成唯一文件名
                                        timestamp = int(time.time())
                                        file_extension = os.path.splitext(image_filename)[1] or ".jpg"
                                        clean_name = "".join(
                                            c for c in name if c.isalnum() or c in (' ', '-', '_')).strip()
                                        if not clean_name:
                                            clean_name = f"item_{excel_row}"
                                        safe_filename = f"{clean_name}_{timestamp}{file_extension}"

                                        final_image_path = os.path.join(images_dir, safe_filename)

                                        # 确保目标文件不冲突
                                        counter = 1
                                        original_path = final_image_path
                                        while os.path.exists(final_image_path):
                                            name_part, ext_part = os.path.splitext(original_path)
                                            final_image_path = f"{name_part}_{counter}{ext_part}"
                                            counter += 1

                                        # 复制文件
                                        shutil.copy2(source_path, final_image_path)
                                        image_path = final_image_path

                                        st.success(f"第{excel_row}行：图片已保存到 {final_image_path}")
                                    else:
                                        st.warning(f"第{excel_row}行：找不到图片文件 '{image_filename}'")
                                elif image_filename:
                                    st.info(f"第{excel_row}行：图片 '{image_filename}' 将在后续手动上传")
                                    image_path = image_filename  # 保存文件名供后续使用

                                # 添加到数据库
                                result = add_item(name, item_type, quantity, safety_stock, unit, location, remark,
                                                  price, image_path)
                                if result:
                                    success_count += 1
                                    st.info(f"第{excel_row}行：物品 '{name}' 导入成功")
                                else:
                                    error_count += 1
                                    error_details.append(f"第{excel_row}行：数据库插入失败")

                            except Exception as e:
                                error_count += 1
                                error_details.append(f"第{excel_row}行：{str(e)}")
                                continue

                        # 清理临时目录
                        if os.path.exists(temp_dir):
                            try:
                                shutil.rmtree(temp_dir)
                                st.info("临时目录已清理")
                            except Exception as e:
                                st.warning(f"清理临时目录失败: {str(e)}")

                        # 显示结果
                        if success_count > 0:
                            st.success(f"✅ 成功导入 {success_count} 条记录！")
                        if error_count > 0:
                            st.error(f"❌ {error_count} 条记录导入失败")
                            with st.expander("查看错误详情"):
                                for error in error_details:
                                    st.error(error)

                        # 设置导入完成状态
                        st.session_state.import_completed = True

                        # 添加刷新按钮
                        if st.button("🔄 刷新页面"):
                            st.session_state.import_completed = False
                            st.rerun()

            else:
                st.info("导入已完成！如需重新导入，请点击下方刷新按钮。")
                if st.button("🔄 重新开始导入"):
                    st.session_state.import_completed = False
                    st.rerun()

        except Exception as e:
            st.error(f"读取Excel文件失败：{str(e)}")
            import traceback

            st.error(f"详细错误信息：{traceback.format_exc()}")
            st.session_state.import_completed = False  # 重置状态

# 标签页4：图片管理
with tab4:
    st.header("🖼️ 图片管理")
    st.info("为已导入的物品上传图片")

    # 获取所有物品
    all_items = get_all_items()
    if all_items:
        # 创建物品选择下拉框
        item_names = [item['name'] for item in all_items]
        selected_item_name = st.selectbox("选择物品", [""] + item_names)

        if selected_item_name:
            # 显示当前图片（如果有的话）
            selected_item = next((item for item in all_items if item['name'] == selected_item_name), None)
            if selected_item and selected_item.get('image_path'):
                current_image = selected_item['image_path']
                if os.path.exists(current_image):
                    st.image(current_image, caption=f"当前图片: {selected_item_name}", width=200)
                else:
                    st.info(f"记录中的图片路径: {current_image} (文件不存在)")

            # 上传新图片
            uploaded_image = st.file_uploader("上传新图片", type=['jpg', 'jpeg', 'png', 'gif'])

            if uploaded_image is not None:
                if st.button("保存图片"):
                    try:
                        # 保存图片
                        images_dir = "images"
                        os.makedirs(images_dir, exist_ok=True)

                        # 生成唯一文件名
                        timestamp = int(time.time())
                        file_extension = os.path.splitext(uploaded_image.name)[1] or ".jpg"
                        clean_name = "".join(
                            c for c in selected_item_name if c.isalnum() or c in (' ', '-', '_')).strip()
                        if not clean_name:
                            clean_name = "item"
                        safe_filename = f"{clean_name}_{timestamp}{file_extension}"

                        image_path = os.path.join(images_dir, safe_filename)

                        # 确保文件名唯一
                        counter = 1
                        original_path = image_path
                        while os.path.exists(image_path):
                            name_part, ext_part = os.path.splitext(original_path)
                            image_path = f"{name_part}_{counter}{ext_part}"
                            counter += 1

                        # 保存文件
                        with open(image_path, "wb") as f:
                            f.write(uploaded_image.getbuffer())

                        # 更新数据库
                        update_item_image(selected_item_name, image_path)

                        st.success(f"图片已保存并关联到物品 '{selected_item_name}'")
                        time.sleep(1)
                        st.rerun()

                    except Exception as e:
                        st.error(f"保存图片失败：{str(e)}")
                        import traceback

                        st.error(f"详细错误信息：{traceback.format_exc()}")
    else:
        st.info("暂无物品，请先导入物品数据")
# 在文件末尾添加调试信息
# with st.expander("🔧 调试信息"):
#     st.subheader("系统状态")
#     st.write(f"当前工作目录: {os.getcwd()}")
#     st.write(f"images目录是否存在: {os.path.exists('images')}")
#
#     if os.path.exists('images'):
#         image_files = os.listdir('images')
#         st.write(f"images目录中的文件数量: {len(image_files)}")
#         if image_files:
#             st.write("images目录中的文件:")
#             for file in image_files[:10]:  # 只显示前10个
#                 st.write(f"  • {file}")
#             if len(image_files) > 10:
#                 st.write(f"  ... 还有 {len(image_files) - 10} 个文件")
#
#     st.subheader("数据库连接测试")
#     try:
#         from database.db_utils import get_db_connection
#
#         conn = get_db_connection()
#         cursor = conn.cursor()
#         cursor.execute("SELECT COUNT(*) FROM items")
#         count = cursor.fetchone()[0]
#         st.write(f"数据库中物品数量: {count}")
#         conn.close()
#         st.success("✅ 数据库连接正常")
#     except Exception as e:
#         st.error(f"❌ 数据库连接失败: {str(e)}")
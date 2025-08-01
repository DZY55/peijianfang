# pages/员工管理.py
import streamlit as st
import sys
import os
import pandas as pd
import re

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_utils import (
    add_employee, get_all_employees, delete_employee, execute_query, execute_update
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

# 页面配置
st.set_page_config(page_title="员工管理", page_icon="👥", layout="wide")

# 页面标题
st.title("👥 员工管理")

# 安全警告
st.warning("⚠️ 注意：本页面涉及员工账号管理，请确保只有授权人员可以访问！")

# 创建两部分布局
col1, col2 = st.columns([1, 2])

# 左侧：添加新员工账号
with col1:
    st.header("➕ 添加新员工账号")

    with st.form("add_employee_form"):
        employee_name = st.text_input("员工姓名*")
        employee_id = st.text_input("工号*", placeholder="10位数字，如：2507180052")
        department = st.selectbox("部门*", [
            "生产部", "维修部", "质检部", "管理部门", "技术部", "采购部"
        ])
        password = st.text_input("设置密码*", type="password")
        confirm_password = st.text_input("确认密码*", type="password")

        submitted = st.form_submit_button("注册员工账号")

        if submitted:
            # 验证必填字段
            if not employee_name or not employee_id or not password or not confirm_password:
                st.error("请填写所有必填字段！")
            elif len(employee_id) != 10 or not employee_id.isdigit():
                st.error("工号格式不正确，请输入10位数字！")
            elif password != confirm_password:
                st.error("两次输入的密码不一致！")
            elif len(password) < 6:
                st.error("密码长度至少6位！")
            else:
                # 注册新员工
                try:
                    if register_user(employee_name, employee_id, department, password, "user"):
                        st.success(f"员工 '{employee_name}' 账号注册成功！")
                        st.rerun()
                    else:
                        st.error("账号注册失败，该工号可能已存在！")
                except Exception as e:
                    st.error(f"账号注册失败：{str(e)}")

# 右侧：员工信息表
with col2:
    st.header("📋 员工信息表")

    # 获取所有员工信息
    employees = get_all_employees()

    if employees:
        # 转换数据格式
        df_employees = pd.DataFrame(employees)
        df_employees = df_employees.rename(columns={
            'employee_name': '员工姓名',
            'employee_id': '工号',
            'department': '部门',
            'role': '角色'
        })

        # 添加密码状态列
        df_employees['密码'] = '********'  # 显示掩码，表示密码已设置

        # 显示员工信息表格
        st.dataframe(df_employees[['员工姓名', '工号', '部门', '角色', '密码']],
                     use_container_width=True, hide_index=True)

        st.markdown("---")
        st.subheader("🔄 密码管理")

        # 密码重置功能
        reset_employee_id = st.text_input("员工工号", placeholder="输入要管理的员工工号")

        # 根据工号显示员工姓名
        selected_employee_name = ""
        if reset_employee_id and len(reset_employee_id) == 10 and reset_employee_id.isdigit():
            for emp in employees:
                if emp['employee_id'] == reset_employee_id:
                    selected_employee_name = emp['employee_name']
                    break
            if selected_employee_name:
                st.info(f"选中员工：{selected_employee_name}")

        new_password = st.text_input("新密码", type="password", key="new_pwd")
        confirm_new_password = st.text_input("确认新密码", type="password", key="confirm_pwd")

        if st.button("重置密码"):
            if reset_employee_id and new_password and confirm_new_password:
                if len(reset_employee_id) != 10 or not reset_employee_id.isdigit():
                    st.error("工号格式不正确，请输入10位数字！")
                elif new_password != confirm_new_password:
                    st.error("两次输入的密码不一致！")
                elif len(new_password) < 6:
                    st.error("密码长度至少6位！")
                elif reset_employee_id == "admin":
                    st.error("不能重置管理员密码！")
                else:
                    try:
                        # 验证员工是否存在
                        employee_exists = False
                        for emp in employees:
                            if emp['employee_id'] == reset_employee_id:
                                employee_exists = True
                                break

                        if not employee_exists:
                            st.error("该工号不存在！")
                        else:
                            # 生成新密码哈希
                            password_hash, salt = hash_password(new_password)

                            # 更新数据库中的密码
                            execute_update("UPDATE employees SET password_hash = ?, salt = ? WHERE employee_id = ?",
                                           (password_hash, salt, reset_employee_id))

                            st.success(f"员工 {selected_employee_name}({reset_employee_id}) 密码重置成功！")
                            st.rerun()
                    except Exception as e:
                        st.error(f"密码重置失败：{str(e)}")
            else:
                st.warning("请填写所有必填字段！")

        st.markdown("---")
        st.subheader("🗑️ 删除员工账号")

        # 删除员工账号
        delete_employee_id = st.text_input("输入要删除的员工工号", key="delete_id")

        # 根据工号显示员工姓名
        delete_employee_name = ""
        if delete_employee_id and len(delete_employee_id) == 10 and delete_employee_id.isdigit():
            for emp in employees:
                if emp['employee_id'] == delete_employee_id:
                    delete_employee_name = emp['employee_name']
                    break
            if delete_employee_name:
                st.info(f"将删除员工：{delete_employee_name}")

        if st.button("删除员工账号"):
            if delete_employee_id:
                if delete_employee_id == "admin":
                    st.error("不能删除管理员账号！")
                elif len(delete_employee_id) != 10 or not delete_employee_id.isdigit():
                    st.error("工号格式不正确，请输入10位数字！")
                else:
                    # 验证员工是否存在
                    employee_exists = False
                    for emp in employees:
                        if emp['employee_id'] == delete_employee_id:
                            employee_exists = True
                            break

                    if not employee_exists:
                        st.error("该工号不存在！")
                    else:
                        try:
                            delete_employee(delete_employee_id)
                            st.success(f"员工工号 {delete_employee_id} 删除成功！")
                            st.rerun()
                        except Exception as e:
                            st.error(f"删除员工账号失败：{str(e)}")
            else:
                st.warning("请输入要删除的员工工号")
    else:
        st.info("暂无员工信息")

# 页面说明
st.markdown("---")
st.info("💡 **使用说明**：\n"
        "- 管理员可以在此页面为员工注册账号\n"
        "- 工号格式为10位数字（如：2507180052）\n"
        "- 密码长度至少6位\n"
        "- 可以重置员工密码\n"
        "- 可以删除员工账号\n"
        "- 管理员账号无法被删除")
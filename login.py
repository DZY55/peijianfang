# login.py
import streamlit as st
import sys
import os
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.auth import authenticate_user

# 检查是否是退出登录操作
try:
    query_params = st.query_params
except:
    query_params = st.experimental_get_query_params()

if st.session_state.get('authenticated', False) and query_params.get('page', [''])[0] == 'login':
    # 退出登录
    st.session_state.authenticated = False
    st.session_state.user_info = None
    st.success("您已成功退出登录！")
    try:
        st.query_params.clear()
    except:
        st.experimental_set_query_params()
    st.stop()


# 登录页面UI
def show_login_page():
    st.title("🔧 配件房管理系统")
    st.markdown("---")

    # 创建居中的登录表单
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("### 用户登录")

        # 登录表单
        with st.form("login_form"):
            employee_id = st.text_input("工号", placeholder="请输入您的工号")
            password = st.text_input("密码", type="password", placeholder="请输入您的密码")
            submitted = st.form_submit_button("登录")

            if submitted:
                if not employee_id or not password:
                    st.error("请输入工号和密码！")
                else:
                    # 验证用户
                    user_info = authenticate_user(employee_id, password)
                    if user_info:
                        # 登录成功
                        st.session_state.authenticated = True
                        st.session_state.user_info = user_info
                        st.session_state.login_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        st.success(f"欢迎，{user_info['employee_name']}！")
                        st.rerun()
                    else:
                        st.error("工号或密码错误，请重新输入！")

    # 显示系统信息
    st.markdown("---")
    st.info("📝 **系统说明**\n\n"
            "- 管理员账号：admin\n"
            "- 默认密码：admin123\n"
            "- 普通员工需要管理员创建账户后方可登录")


# 如果已经登录且访问的是退出登录页面，则显示退出确认
if st.session_state.get('authenticated', False) and query_params.get('page', [''])[0] == 'login':
    st.title("🚪 退出登录")
    st.warning("您确定要退出登录吗？")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("确认退出"):
            st.session_state.authenticated = False
            st.session_state.user_info = None
            st.success("您已成功退出登录！")
            st.rerun()
    with col2:
        if st.button("取消"):
            st.switch_page("pages/欢迎页面.py")
else:
    # 显示登录页面
    show_login_page()
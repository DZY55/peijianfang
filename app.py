# app.py
import streamlit as st
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.auth import create_admin_account
from database.init_db import init_database

# 初始化数据库
init_database()

# 创建默认管理员账户
create_admin_account()

# 设置页面配置
st.set_page_config(
    page_title="配件房管理系统",
    page_icon="🔧",
    layout="wide"
)

# 初始化会话状态
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_info = None


# 登录页面函数
def login_page():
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
                    from utils.auth import authenticate_user
                    user_info = authenticate_user(employee_id, password)
                    if user_info:
                        # 登录成功
                        st.session_state.authenticated = True
                        st.session_state.user_info = user_info
                        from datetime import datetime
                        st.session_state.login_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        st.success(f"欢迎，{user_info['employee_name']}！")
                        st.rerun()
                    else:
                        st.error("工号或密码错误，请重新输入！")

    # 显示系统信息
    st.markdown("---")
    st.info("📝 **系统说明**\n\n"
            "- 请联系管理员获取账号信息")


# 退出登录函数
def logout_page():
    st.title("🚪 退出登录")
    st.warning("您确定要退出登录吗？")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("确认退出", type="primary"):
            st.session_state.authenticated = False
            st.session_state.user_info = None
            st.success("您已成功退出登录！")
            st.rerun()
    with col2:
        if st.button("取消"):
            # 返回欢迎页面
            from datetime import datetime
            st.query_params["page"] = "欢迎页面"
            st.rerun()


# 构建导航
if not st.session_state.authenticated:
    # 未登录时只显示登录页面
    login_pg = st.Page(login_page, title="登录", icon="🔑")
    pg = st.navigation([login_pg])
else:
    # 登录后显示功能页面
    pages = []

    # 添加欢迎页面
    welcome_page = st.Page("pages/欢迎页面.py", title="欢迎", icon="👋")
    pages.append(welcome_page)

    if st.session_state.user_info['role'] == 'admin':
        # 管理员页面
        pages.extend([
            st.Page("pages/实时数据监控台.py", title="实时数据监控台", icon="📊"),
            st.Page("pages/物品管理.py", title="物品管理", icon="📦"),
            st.Page("pages/出库登记_管理员.py", title="出库登记", icon="📤"),
            st.Page("pages/归还登记_管理员.py", title="归还登记", icon="📥"),
            st.Page("pages/新购登记.py", title="新购登记", icon="➕"),
            st.Page("pages/库存预警.py", title="库存预警", icon="⚠️"),
            st.Page("pages/员工管理.py", title="员工管理", icon="👥"),
        ])
    else:
        # 普通用户页面
        pages.extend([
            st.Page("pages/出库登记_用户.py", title="出库登记", icon="📤"),
            st.Page("pages/归还登记_用户.py", title="归还登记", icon="📥"),
        ])

    # 添加退出登录页面
    logout_pg = st.Page(logout_page, title="退出登录", icon="🚪")
    pages.append(logout_pg)

    pg = st.navigation(pages)

pg.run()
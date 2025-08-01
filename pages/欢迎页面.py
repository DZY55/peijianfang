# pages/欢迎页面.py
import streamlit as st
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.helpers import get_current_time

# 检查登录状态
if 'authenticated' not in st.session_state or not st.session_state.authenticated:
    st.warning("请先登录！")
    st.stop()

# 页面配置
st.set_page_config(page_title="欢迎使用配件房管理系统", page_icon="👋", layout="wide")

# 页面标题
st.title("👋 欢迎使用配件房管理系统")

# 用户信息显示
user_info = st.session_state.user_info
if user_info['role'] == 'admin':
    st.subheader(f"你好，系统管理员")
else:
    st.subheader(f"你好，{user_info['employee_name']}")

# 功能概览
st.markdown("---")
st.header("📋 功能概览")

if user_info['role'] == 'admin':
    # 管理员功能概览
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📊 数据监控")
        st.write("- 实时数据监控台")
        st.write("- 库存统计分析")

    with col2:
        st.markdown("### 📦 物品管理")
        st.write("- 物品信息维护")
        st.write("- 库存预警管理")
        st.write("- 新购物品登记")

    with col3:
        st.markdown("### 👥 人员管理")
        st.write("- 员工账号管理")
        st.write("- 权限分配")

    st.markdown("---")
    st.markdown("### 📋 业务操作")
    col4, col5, col6 = st.columns(3)

    with col4:
        st.write("- 出库登记管理")
        st.write("- 归还登记管理")

    with col5:
        st.write("- 新购入库登记")
        st.write("- 请购单管理")

    with col6:
        st.write("- 借用记录查询")
        st.write("- 归还记录查询")

    st.info("您拥有系统的全部管理权限")
else:
    # 普通用户功能概览
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📦 我的借用")
        st.write("- 工具借用申请")
        st.write("- 配件领用申请")
        st.write("- 借用记录查询")

    with col2:
        st.markdown("### 📋 我的归还")
        st.write("- 工具归还登记")
        st.write("- 待归还物品查看")

    st.info("您可以进行物品借用和归还操作")

# 系统信息
st.markdown("---")
st.markdown("### ⏰ 系统信息")
st.write(f"当前时间：{get_current_time()}")
st.write(f"登录时间：{st.session_state.get('login_time', get_current_time())}")

# 使用说明
st.markdown("---")
st.markdown("### ℹ️ 使用说明")
st.info("请使用左侧导航栏选择您要使用的功能模块")
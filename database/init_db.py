# database/init_db.py
import sqlite3
import os

# 确保database目录存在
os.makedirs('database', exist_ok=True)


def init_database():
    """
    初始化数据库，创建所有需要的表
    """
    conn = sqlite3.connect('database/peijianfang.db')
    cursor = conn.cursor()

    # 1. 员工表（用于登录认证）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_name TEXT NOT NULL,        -- 员工姓名
            employee_id TEXT UNIQUE NOT NULL,   -- 工号（账号）
            department TEXT NOT NULL,           -- 部门
            password_hash TEXT NOT NULL,        -- 密码哈希值
            role TEXT DEFAULT 'user'            -- 角色：admin 或 user
        )
    ''')

    # 2. 物品表（添加单价和图片字段）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,                 -- 物品名称
            type TEXT NOT NULL,                 -- 类型：工具 或 配件
            quantity INTEGER NOT NULL,          -- 数量
            safety_stock INTEGER NOT NULL,      -- 安全库存
            unit TEXT NOT NULL,                 -- 单位
            location TEXT NOT NULL,             -- 位置（如 A-01-01）
            remark TEXT,                        -- 备注
            price REAL DEFAULT 0.0,             -- 单价
            image_path TEXT                     -- 图片路径
        )
    ''')

    # 3. 出库记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS outbound_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_name TEXT NOT NULL,        -- 借出员工姓名
            employee_id TEXT NOT NULL,          -- 借出员工工号
            item_name TEXT NOT NULL,            -- 物品名称
            item_type TEXT NOT NULL,            -- 物品类型
            quantity INTEGER NOT NULL,          -- 数量
            outbound_time TEXT NOT NULL,        -- 出库时间
            status TEXT NOT NULL,               -- 状态：未归还/已归还/已领用
            remark TEXT                         -- 备注
        )
    ''')

    # 4. 归还记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS return_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_name TEXT NOT NULL,        -- 归还员工姓名
            employee_id TEXT NOT NULL,          -- 归还员工工号
            item_name TEXT NOT NULL,            -- 物品名称
            item_type TEXT NOT NULL,            -- 物品类型
            quantity INTEGER NOT NULL,          -- 数量
            outbound_id INTEGER NOT NULL,       -- 对应的出库记录ID
            return_time TEXT NOT NULL,          -- 归还时间
            remark TEXT                         -- 备注
        )
    ''')

    # 5. 新购入库记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,            -- 物品名称
            item_type TEXT NOT NULL,            -- 物品类型
            quantity INTEGER NOT NULL,          -- 数量
            purchase_time TEXT NOT NULL,        -- 入库时间
            remark TEXT                         -- 备注
        )
    ''')

    # 6. 请购单记录表（库存预警生成）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requisition_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,            -- 物品名称
            item_type TEXT NOT NULL,            -- 物品类型
            current_stock INTEGER NOT NULL,     -- 当前库存
            safety_stock INTEGER NOT NULL,      -- 安全库存
            needed_quantity INTEGER NOT NULL,   -- 需请购数量
            remark TEXT                         -- 备注
        )
    ''')

    # 7. 新增：新购记录关联表（存储请购人和供应商信息）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_associations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_record_id INTEGER NOT NULL,    -- 对应的新购记录ID
            requester_name TEXT NOT NULL,           -- 请购人姓名
            requester_id TEXT NOT NULL,             -- 请购人工号
            supplier TEXT NOT NULL,                 -- 供应商
            FOREIGN KEY (purchase_record_id) REFERENCES purchase_records (id)
        )
    ''')

    # 提交更改并关闭连接
    conn.commit()
    conn.close()

    print("数据库初始化完成！")


if __name__ == "__main__":
    init_database()
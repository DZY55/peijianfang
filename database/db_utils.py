# database/db_utils.py
import sqlite3
from datetime import datetime
from typing import List, Dict, Tuple, Optional
import os

DB_PATH = 'database/peijianfang.db'


def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
    return conn


def execute_query(query: str, params: tuple = ()) -> List[Dict]:
    """执行查询并返回结果"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    results = cursor.fetchall()
    conn.close()
    return [dict(row) for row in results]


def execute_update(query: str, params: tuple = ()) -> int:
    """执行更新操作（INSERT, UPDATE, DELETE）"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    conn.commit()
    row_count = cursor.rowcount
    conn.close()
    return row_count


# 员工相关操作
def add_employee(employee_name: str, employee_id: str, department: str, password_hash: str, role: str = 'user'):
    """添加员工"""
    query = '''
        INSERT INTO employees (employee_name, employee_id, department, password_hash, role)
        VALUES (?, ?, ?, ?, ?)
    '''
    return execute_update(query, (employee_name, employee_id, department, password_hash, role))


def get_employee_by_id(employee_id: str) -> Optional[Dict]:
    """根据工号获取员工信息"""
    query = 'SELECT * FROM employees WHERE employee_id = ?'
    results = execute_query(query, (employee_id,))
    return results[0] if results else None


def get_all_employees():
    """获取所有员工信息"""
    query = 'SELECT employee_name, employee_id, department, role FROM employees'
    return execute_query(query)


def delete_employee(employee_id: str):
    """删除员工"""
    query = 'DELETE FROM employees WHERE employee_id = ?'
    return execute_update(query, (employee_id,))


# 物品相关操作
def add_item(name: str, item_type: str, quantity: int, safety_stock: int, unit: str, location: str, remark: str = '',
             price: float = 0.0, image_path: str = ''):
    """添加物品（包含单价和图片）"""
    query = '''
        INSERT INTO items (name, type, quantity, safety_stock, unit, location, remark, price, image_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    '''
    return execute_update(query, (name, item_type, quantity, safety_stock, unit, location, remark, price, image_path))


def get_all_items():
    """获取所有物品（包含单价和图片）"""
    query = 'SELECT * FROM items'
    return execute_query(query)


def search_items(keyword: str):
    """根据关键词搜索物品（包含单价和图片）"""
    query = 'SELECT * FROM items WHERE name LIKE ?'
    return execute_query(query, (f'%{keyword}%',))


def update_item_quantity(item_id: int, new_quantity: int):
    """更新物品数量"""
    query = 'UPDATE items SET quantity = ? WHERE id = ?'
    return execute_update(query, (new_quantity, item_id))


def delete_item(item_id: int):
    """删除物品"""
    query = 'DELETE FROM items WHERE id = ?'
    return execute_update(query, (item_id,))


def get_item_by_name(name: str) -> Optional[Dict]:
    """根据名称获取物品信息（包含单价和图片）"""
    query = 'SELECT * FROM items WHERE name = ?'
    results = execute_query(query, (name,))
    return results[0] if results else None


def get_item_by_id(item_id: int) -> Optional[Dict]:
    """根据ID获取物品信息（包含单价和图片）"""
    query = 'SELECT * FROM items WHERE id = ?'
    results = execute_query(query, (item_id,))
    return results[0] if results else None


def update_item_image(item_name: str, image_path: str):
    """更新物品图片路径"""
    query = 'UPDATE items SET image_path = ? WHERE name = ?'
    return execute_update(query, (image_path, item_name))


# 出库相关操作
def add_outbound_record(employee_name: str, employee_id: str, item_name: str, item_type: str,
                        quantity: int, outbound_time: str, status: str, remark: str = ''):
    """添加出库记录"""
    query = '''
        INSERT INTO outbound_records (employee_name, employee_id, item_name, item_type, quantity, 
                                     outbound_time, status, remark)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    '''
    return execute_update(query, (employee_name, employee_id, item_name, item_type, quantity,
                                  outbound_time, status, remark))


def get_all_outbound_records():
    """获取所有出库记录"""
    query = 'SELECT * FROM outbound_records ORDER BY outbound_time DESC'
    return execute_query(query)


def get_user_outbound_records(employee_id: str):
    """获取指定用户的出库记录"""
    query = 'SELECT * FROM outbound_records WHERE employee_id = ? ORDER BY outbound_time DESC'
    return execute_query(query, (employee_id,))


def get_pending_return_records(employee_id: str = None):
    """获取待归还记录（工具类型且状态为未归还）"""
    if employee_id:
        query = 'SELECT * FROM outbound_records WHERE item_type = "工具" AND status = "未归还" AND employee_id = ? ORDER BY outbound_time DESC'
        return execute_query(query, (employee_id,))
    else:
        query = 'SELECT * FROM outbound_records WHERE item_type = "工具" AND status = "未归还" ORDER BY outbound_time DESC'
        return execute_query(query)


def update_outbound_status(record_id: int, new_status: str):
    """更新出库记录状态"""
    query = 'UPDATE outbound_records SET status = ? WHERE id = ?'
    return execute_update(query, (new_status, record_id))


# 归还相关操作
def add_return_record(employee_name: str, employee_id: str, item_name: str, item_type: str,
                      quantity: int, outbound_id: int, return_time: str, remark: str = ''):
    """添加归还记录"""
    query = '''
        INSERT INTO return_records (employee_name, employee_id, item_name, item_type, quantity,
                                   outbound_id, return_time, remark)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    '''
    return execute_update(query, (employee_name, employee_id, item_name, item_type, quantity,
                                  outbound_id, return_time, remark))


def get_all_return_records():
    """获取所有归还记录"""
    query = 'SELECT * FROM return_records ORDER BY return_time DESC'
    return execute_query(query)


# 在 database/db_utils.py 中修改 add_purchase_record 函数，使其返回新插入记录的ID

def add_purchase_record(item_name: str, item_type: str, quantity: int, purchase_time: str, remark: str = ''):
    """添加新购入库记录，返回新插入记录的ID"""
    query = '''
        INSERT INTO purchase_records (item_name, item_type, quantity, purchase_time, remark)
        VALUES (?, ?, ?, ?, ?)
    '''
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, (item_name, item_type, quantity, purchase_time, remark))
    conn.commit()
    record_id = cursor.lastrowid  # 获取新插入记录的ID
    conn.close()
    return record_id  # 返回新插入记录的ID


def get_all_purchase_records():
    """获取所有新购入库记录"""
    query = 'SELECT * FROM purchase_records ORDER BY purchase_time DESC'
    return execute_query(query)


def get_purchase_record_by_id(record_id: int) -> Optional[Dict]:
    """根据ID获取新购记录"""
    query = 'SELECT * FROM purchase_records WHERE id = ?'
    results = execute_query(query, (record_id,))
    return results[0] if results else None


# 新增：新购记录关联操作
def add_purchase_association(purchase_record_id: int, requester_name: str, requester_id: str, supplier: str):
    """添加新购记录关联信息（请购人和供应商）"""
    query = '''
        INSERT INTO purchase_associations (purchase_record_id, requester_name, requester_id, supplier)
        VALUES (?, ?, ?, ?)
    '''
    return execute_update(query, (purchase_record_id, requester_name, requester_id, supplier))


def get_purchase_association(purchase_record_id: int) -> Optional[Dict]:
    """根据新购记录ID获取关联信息"""
    query = 'SELECT * FROM purchase_associations WHERE purchase_record_id = ?'
    results = execute_query(query, (purchase_record_id,))
    return results[0] if results else None


def get_all_purchase_associations():
    """获取所有新购记录关联信息"""
    query = 'SELECT * FROM purchase_associations'
    return execute_query(query)


# 请购单相关操作
def add_requisition_record(item_name: str, item_type: str, current_stock: int,
                           safety_stock: int, needed_quantity: int, remark: str = ''):
    """添加请购记录"""
    query = '''
        INSERT INTO requisition_records (item_name, item_type, current_stock, safety_stock, needed_quantity, remark)
        VALUES (?, ?, ?, ?, ?, ?)
    '''
    return execute_update(query, (item_name, item_type, current_stock, safety_stock, needed_quantity, remark))


def get_all_requisition_records():
    """获取所有请购记录"""
    query = 'SELECT * FROM requisition_records'
    return execute_query(query)


def clear_requisition_records():
    """清空请购记录"""
    query = 'DELETE FROM requisition_records'
    return execute_update(query)


# 库存预警相关操作
def get_low_stock_items():
    """获取低于安全库存的物品"""
    query = 'SELECT * FROM items WHERE quantity < safety_stock'
    return execute_query(query)


# 统计相关操作
def get_inventory_summary():
    """获取库存汇总信息"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 库存总量
    cursor.execute('SELECT SUM(quantity) FROM items')
    total_quantity = cursor.fetchone()[0] or 0

    # 物品种数
    cursor.execute('SELECT COUNT(*) FROM items')
    item_count = cursor.fetchone()[0]

    # 库存预警数
    cursor.execute('SELECT COUNT(*) FROM items WHERE quantity < safety_stock')
    alert_count = cursor.fetchone()[0]

    # 未还工具数
    cursor.execute('SELECT COUNT(*) FROM outbound_records WHERE item_type = "工具" AND status = "未归还"')
    unreturned_count = cursor.fetchone()[0]

    conn.close()

    return {
        'total_quantity': total_quantity,
        'item_count': item_count,
        'alert_count': alert_count,
        'unreturned_count': unreturned_count
    }


def get_top_items(limit: int = 5):
    """获取热门物品排行榜"""
    query = '''
        SELECT item_name, COUNT(*) as count
        FROM outbound_records
        GROUP BY item_name
        ORDER BY count DESC
        LIMIT ?
    '''
    return execute_query(query, (limit,))


def get_tool_status_stats():
    """获取工具状态统计"""
    query = '''
        SELECT status, COUNT(*) as count
        FROM outbound_records
        WHERE item_type = "工具"
        GROUP BY status
    '''
    return execute_query(query)


def get_daily_outbound_counts(days: int = 7):
    """获取每日出库次数统计"""
    query = '''
        SELECT DATE(outbound_time) as date, COUNT(*) as count
        FROM outbound_records
        WHERE outbound_time >= date('now', '-{} days')
        GROUP BY DATE(outbound_time)
        ORDER BY date
    '''.format(days)
    return execute_query(query)


def get_all_outbound_records_with_associations():
    """获取所有出库记录及其关联信息"""
    # 这个函数可以根据需要扩展，用于获取带有更多关联信息的记录
    return get_all_outbound_records()
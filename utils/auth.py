# utils/auth.py
import hashlib
import secrets
from database.db_utils import get_employee_by_id


def hash_password(password: str, salt: str = None) -> tuple:
    """
    对密码进行哈希处理
    返回 (哈希值, 盐值)
    """
    if salt is None:
        salt = secrets.token_hex(16)

    # 使用 SHA-256 哈希算法
    pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('ascii'), 100000)
    return (pwdhash.hex(), salt)


def verify_password(stored_password_hash: str, salt: str, provided_password: str) -> bool:
    """
    验证提供的密码是否与存储的哈希值匹配
    """
    pwdhash, _ = hash_password(provided_password, salt)
    return pwdhash == stored_password_hash


def authenticate_user(employee_id: str, password: str) -> dict:
    """
    验证用户登录
    返回用户信息字典，如果验证失败返回 None
    """
    # 从数据库获取用户信息
    user = get_employee_by_id(employee_id)

    if user is None:
        return None

    # 验证密码
    if verify_password(user['password_hash'], user['salt'], password):
        return {
            'employee_id': user['employee_id'],
            'employee_name': user['employee_name'],
            'department': user['department'],
            'role': user['role']
        }

    return None


def create_admin_account():
    """
    创建默认管理员账户（用于初始化系统）
    工号：admin
    密码：admin123
    """
    # 检查是否已存在管理员账户
    admin_user = get_employee_by_id('admin')
    if admin_user is not None:
        return False

    # 创建管理员账户
    from database.db_utils import add_employee

    # 生成密码哈希
    password_hash, salt = hash_password('admin123')

    # 添加管理员账户到数据库
    try:
        add_employee(
            employee_name='系统管理员',
            employee_id='admin',
            department='管理部门',
            password_hash=password_hash,
            role='admin'
        )

        # 更新数据库，添加盐值字段（如果不存在）
        from database.db_utils import execute_update
        try:
            execute_update("ALTER TABLE employees ADD COLUMN salt TEXT")
        except:
            pass  # 字段可能已存在

        # 保存盐值
        execute_update("UPDATE employees SET salt = ? WHERE employee_id = ?", (salt, 'admin'))

        return True
    except Exception as e:
        print(f"创建管理员账户失败: {e}")
        return False


def register_user(employee_name: str, employee_id: str, department: str, password: str, role: str = 'user'):
    """
    注册新用户
    """
    from database.db_utils import add_employee

    # 生成密码哈希和盐值
    password_hash, salt = hash_password(password)

    # 添加用户到数据库
    try:
        add_employee(employee_name, employee_id, department, password_hash, role)

        # 保存盐值
        from database.db_utils import execute_update
        execute_update("UPDATE employees SET salt = ? WHERE employee_id = ?", (salt, employee_id))

        return True
    except Exception as e:
        print(f"注册用户失败: {e}")
        return False
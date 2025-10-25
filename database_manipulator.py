"""
数据库操作模块
提供数据库连接和数据操作的相关函数
"""
import pymysql
from config import config
from logger_config import setup_logger

# 初始化数据库操作日志记录器
db_logger = setup_logger(
    name='database',
    log_file='logs/database.log',
    console_level=20  # INFO级别
)


def get_connection():
    """
    获取数据库连接
    :return: 数据库连接对象
    """
    db_config = config.database
    db_logger.debug(f"正在连接数据库: {db_config.get('host')}:{db_config.get('port')}/{db_config.get('database')}")
    try:
        conn = pymysql.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 3306),
            user=db_config.get('user'),
            password=db_config.get('password'),
            database=db_config.get('database'),
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        db_logger.debug("数据库连接成功")
        return conn
    except Exception as e:
        db_logger.error(f"数据库连接失败: {e}")
        raise


# ==================== 帖子相关操作 ====================

def insert_batch_posts(posts):
    """
    批量插入帖子数据到 dis_forum_post 表
    :param posts: 帖子数据列表，每个元素为元组或列表，包含帖子的各个字段
    :return: None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO dis_forum_post (
                pid, fid, tid, first, author, authorid, subject, dateline, 
                message, useip, port, invisible, anonymous, usesig, htmlon, 
                bbcodeoff, smileyoff, parseurloff, attachment, rate, ratetimes, 
                status, tags, comment, replycredit, position, lastedit_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                dateline = VALUES(dateline),
                message = VALUES(message),
                invisible = VALUES(invisible)
        """
        db_logger.info(f"执行批量插入帖子 SQL，数量: {len(posts)}")
        db_logger.debug(f"SQL语句: {query.strip()}")
        db_logger.debug(f"数据:\n{chr(10).join(str(post) for post in posts) if len(posts) > 0 else '[]'}")
        
        cursor.executemany(query, posts)
        conn.commit()
        db_logger.info(f"批量插入帖子成功，数量: {len(posts)}")
    except Exception as e:
        if conn:
            conn.rollback()
        db_logger.error(f"批量插入帖子失败: {e}")
        db_logger.exception("详细错误信息:")
        raise
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_post_by_pid(pid):
    """
    根据 pid 获取帖子信息
    :param pid: 帖子 ID
    :return: 帖子信息字典，如果不存在返回 None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT * FROM dis_forum_post WHERE pid = %s"
        db_logger.debug(f"执行查询 SQL: {sql}, 参数: pid={pid}")
        cursor.execute(sql, (pid,))
        result = cursor.fetchone()
        db_logger.debug(f"查询结果: {'找到数据' if result else '未找到数据'}")
        return result
    except Exception as e:
        db_logger.error(f"查询帖子失败 (pid={pid}): {e}")
        return None
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_posts_by_tid(tid):
    """
    根据 tid 获取该主题下的所有帖子
    :param tid: 主题 ID
    :return: 帖子列表
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT * FROM dis_forum_post WHERE tid = %s ORDER BY position ASC"
        db_logger.debug(f"执行查询 SQL: {sql}, 参数: tid={tid}")
        cursor.execute(sql, (tid,))
        results = cursor.fetchall()
        db_logger.debug(f"查询到 {len(results)} 条帖子数据 (tid={tid})")
        return results
    except Exception as e:
        db_logger.error(f"查询主题帖子失败 (tid={tid}): {e}")
        return []
    finally:
        if conn:
            cursor.close()
            conn.close()


# ==================== 主题相关操作 ====================

def insert_batch_threads(threads):
    """
    批量插入主题数据到 dis_forum_thread 表
    :param threads: 主题数据列表
    :return: None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO dis_forum_thread (
                tid, fid, posttableid, typeid, sortid, readperm, price, author, 
                authorid, subject, dateline, lastpost, lastposter, views, replies, 
                displayorder, highlight, digest, rate, special, attachment, moderated, 
                closed, stickreply, recommends, recommend_add, recommend_sub, heats, 
                status, isgroup, favtimes, sharetimes, stamp, icon, pushedaid, cover, 
                replycredit, relatebytag, maxposition, bgcolor, comments, hidden
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                lastpost = VALUES(lastpost),
                lastposter = VALUES(lastposter),
                views = VALUES(views),
                replies = VALUES(replies),
                maxposition = VALUES(maxposition)
        """
        db_logger.info(f"执行批量插入主题 SQL，数量: {len(threads)}")
        db_logger.debug(f"SQL语句: {query.strip()}")
        db_logger.debug(f"数据:\n{chr(10).join(str(thread) for thread in threads) if len(threads) > 0 else '[]'}")
        
        cursor.executemany(query, threads)
        conn.commit()
        db_logger.info(f"批量插入主题成功，数量: {len(threads)}")
    except Exception as e:
        if conn:
            conn.rollback()
        db_logger.error(f"批量插入主题失败: {e}")
        db_logger.exception("详细错误信息:")
        raise
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_thread_by_tid(tid):
    """
    根据 tid 获取主题信息
    :param tid: 主题 ID
    :return: 主题信息字典，如果不存在返回 None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT * FROM dis_forum_thread WHERE tid = %s"
        db_logger.debug(f"执行查询 SQL: {sql}, 参数: tid={tid}")
        cursor.execute(sql, (tid,))
        result = cursor.fetchone()
        db_logger.debug(f"查询结果: {'找到数据' if result else '未找到数据'}")
        return result
    except Exception as e:
        db_logger.error(f"查询主题失败 (tid={tid}): {e}")
        return None
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_all_tids():
    """
    从数据库读取所有已存在的 tid
    :return: tid 列表
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT tid FROM dis_forum_thread ORDER BY tid"
        db_logger.debug(f"执行查询 SQL: {sql}")
        cursor.execute(sql)
        tids = [row['tid'] for row in cursor.fetchall()]
        db_logger.info(f"读取到 {len(tids)} 个主题 tid")
        return tids
    except Exception as e:
        db_logger.error(f"读取 tid 失败: {e}")
        return []
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_missing_tids(latest_tid):
    """
    返回数据库中不存在的 tid 列表（从 1 到 latest_tid）
    :param latest_tid: 当前最新 tid
    :return: 缺失的 tid 列表
    """
    db_logger.info(f"开始查找缺失的 tid (范围: 1 到 {latest_tid})")
    existing_tids = set(get_all_tids())
    all_tids = set(range(1, latest_tid + 1))
    missing_tids = sorted(list(all_tids - existing_tids))
    db_logger.info(f"发现 {len(missing_tids)} 个缺失的 tid")
    if missing_tids and len(missing_tids) <= 20:
        db_logger.debug(f"缺失的 tid 列表: {missing_tids}")
    return missing_tids


# ==================== 点赞数据相关操作 ====================

def insert_batch_hotreply_numbers(hotreply_data):
    """
    批量插入点赞数据到 dis_forum_hotreply_number 表
    :param hotreply_data: 点赞数据列表
    :return: None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO dis_forum_hotreply_number (pid, tid, support, against, total)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                support = VALUES(support),
                against = VALUES(against),
                total = VALUES(total)
        """
        db_logger.info(f"执行批量插入点赞数据 SQL，数量: {len(hotreply_data)}")
        db_logger.debug(f"SQL语句: {query.strip()}")
        db_logger.debug(f"数据:\n{chr(10).join(str(data) for data in hotreply_data) if len(hotreply_data) > 0 else '[]'}")
        
        cursor.executemany(query, hotreply_data)
        conn.commit()
        db_logger.info(f"批量插入点赞数据成功，数量: {len(hotreply_data)}")
    except Exception as e:
        if conn:
            conn.rollback()
        db_logger.error(f"批量插入点赞数据失败: {e}")
        db_logger.exception("详细错误信息:")
        raise
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_hotreply_by_pid(pid):
    """
    根据 pid 获取点赞信息
    :param pid: 帖子 ID
    :return: 点赞信息字典，如果不存在返回 None
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT * FROM dis_forum_hotreply_number WHERE pid = %s"
        db_logger.debug(f"执行查询 SQL: {sql}, 参数: pid={pid}")
        cursor.execute(sql, (pid,))
        result = cursor.fetchone()
        db_logger.debug(f"查询结果: {'找到数据' if result else '未找到数据'}")
        return result
    except Exception as e:
        db_logger.error(f"查询点赞数据失败 (pid={pid}): {e}")
        return None
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_hotreply_by_tid(tid):
    """
    根据 tid 获取该主题下所有帖子的点赞信息
    :param tid: 主题 ID
    :return: 点赞信息列表
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT * FROM dis_forum_hotreply_number WHERE tid = %s ORDER BY total DESC"
        db_logger.debug(f"执行查询 SQL: {sql}, 参数: tid={tid}")
        cursor.execute(sql, (tid,))
        results = cursor.fetchall()
        db_logger.debug(f"查询到 {len(results)} 条点赞数据 (tid={tid})")
        return results
    except Exception as e:
        db_logger.error(f"查询主题点赞数据失败 (tid={tid}): {e}")
        return []
    finally:
        if conn:
            cursor.close()
            conn.close()


def get_max_pid():
    """
    获取数据库中最大的 pid
    :return: 最大的 pid，如果没有数据则返回 0
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "SELECT MAX(pid) as max_pid FROM dis_forum_post"
        db_logger.debug(f"执行查询 SQL: {sql}")
        cursor.execute(sql)
        result = cursor.fetchone()
        max_pid = result['max_pid'] if result and result['max_pid'] else 0
        db_logger.debug(f"数据库中最大的 pid: {max_pid}")
        return max_pid
    except Exception as e:
        db_logger.error(f"查询最大 pid 失败: {e}")
        return 0
    finally:
        if conn:
            cursor.close()
            conn.close()

"""
数据库初始化脚本
用于检查和创建数据库及表结构
"""
import pymysql
from config import config


def init_database():
    """
    初始化数据库和表结构
    1. 检查数据库是否存在，不存在则创建
    2. 检查 dis_forum_post 表是否存在，不存在则创建
    3. 检查 dis_forum_thread 表是否存在，不存在则创建
    4. 检查 dis_forum_hotreply_number 表是否存在，不存在则创建
    """
    db_config = config.database
    
    # 第一步：连接 MySQL 服务器（不指定数据库）
    print("正在连接 MySQL 服务器...")
    conn = None
    try:
        conn = pymysql.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 3306),
            user=db_config.get('user'),
            password=db_config.get('password'),
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = conn.cursor()
        
        # 检查数据库是否存在
        database_name = db_config.get('database')
        print(f"检查数据库 '{database_name}' 是否存在...")
        
        cursor.execute(f"SHOW DATABASES LIKE '{database_name}'")
        result = cursor.fetchone()
        
        if not result:
            # 数据库不存在，创建数据库
            print(f"数据库 '{database_name}' 不存在，正在创建...")
            cursor.execute(f"CREATE DATABASE `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"数据库 '{database_name}' 创建成功！")
        else:
            print(f"数据库 '{database_name}' 已存在")
        
        # 选择数据库
        cursor.execute(f"USE `{database_name}`")
        
        # 检查表是否存在
        print("检查表 'dis_forum_post' 是否存在...")
        cursor.execute("SHOW TABLES LIKE 'dis_forum_post'")
        result = cursor.fetchone()
        
        if not result:
            # 表不存在，创建表
            print("表 'dis_forum_post' 不存在，正在创建...")
            
            create_table_sql = """
            CREATE TABLE dis_forum_post
            (
                pid         INT UNSIGNED                          NOT NULL,
                fid         MEDIUMINT UNSIGNED        DEFAULT '0' NOT NULL,
                tid         MEDIUMINT UNSIGNED        DEFAULT '0' NOT NULL,
                first       TINYINT(1)                DEFAULT 0   NOT NULL,
                author      VARCHAR(15)               DEFAULT ''  NOT NULL,
                authorid    MEDIUMINT UNSIGNED        DEFAULT '0' NOT NULL,
                subject     VARCHAR(80)               DEFAULT ''  NOT NULL,
                dateline    INT UNSIGNED              DEFAULT '0' NOT NULL,
                message     LONGTEXT                              NOT NULL,
                useip       VARCHAR(45) CHARSET ascii DEFAULT ''  NOT NULL,
                port        SMALLINT UNSIGNED         DEFAULT '0' NOT NULL,
                invisible   TINYINT(1)                DEFAULT 0   NOT NULL,
                anonymous   TINYINT(1)                DEFAULT 0   NOT NULL,
                usesig      TINYINT(1)                DEFAULT 0   NOT NULL,
                htmlon      TINYINT(1)                DEFAULT 0   NOT NULL,
                bbcodeoff   TINYINT(1)                DEFAULT 0   NOT NULL,
                smileyoff   TINYINT(1)                DEFAULT 0   NOT NULL,
                parseurloff TINYINT(1)                DEFAULT 0   NOT NULL,
                attachment  TINYINT(1)                DEFAULT 0   NOT NULL,
                rate        SMALLINT                  DEFAULT 0   NOT NULL,
                ratetimes   TINYINT UNSIGNED          DEFAULT '0' NOT NULL,
                status      INT                       DEFAULT 0   NOT NULL,
                tags        VARCHAR(255)              DEFAULT '0' NOT NULL,
                comment     TINYINT(1)                DEFAULT 0   NOT NULL,
                replycredit INT                       DEFAULT 0   NOT NULL,
                position    INT UNSIGNED              DEFAULT '0' NOT NULL,
                lastedit_id INT UNSIGNED              DEFAULT '0' NOT NULL,
                PRIMARY KEY (tid, position),
                CONSTRAINT pid UNIQUE (pid)
            ) COLLATE = utf8mb4_unicode_ci
            """
            
            cursor.execute(create_table_sql)
            print("表 'dis_forum_post' 创建成功！")
            
            # 创建索引
            print("正在创建索引...")
            indexes = [
                "CREATE INDEX authorid ON dis_forum_post (authorid, invisible)",
                "CREATE INDEX dateline ON dis_forum_post (dateline)",
                "CREATE INDEX displayorder ON dis_forum_post (tid, invisible, dateline)",
                "CREATE INDEX fid ON dis_forum_post (fid)",
                "CREATE INDEX first ON dis_forum_post (tid, first)",
                "CREATE INDEX idx_position ON dis_forum_post (position)",
                "CREATE INDEX invisible ON dis_forum_post (invisible)"
            ]
            
            for index_sql in indexes:
                cursor.execute(index_sql)
            
            print("所有索引创建成功！")
        else:
            print("表 'dis_forum_post' 已存在")
        
        # 检查 dis_forum_thread 表是否存在
        print("\n检查表 'dis_forum_thread' 是否存在...")
        cursor.execute("SHOW TABLES LIKE 'dis_forum_thread'")
        result = cursor.fetchone()
        
        if not result:
            # 表不存在，创建表
            print("表 'dis_forum_thread' 不存在，正在创建...")
            
            create_thread_table_sql = """
            CREATE TABLE dis_forum_thread
            (
                tid           MEDIUMINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                fid           MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL,
                posttableid   SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                typeid        SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                sortid        SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                readperm      TINYINT UNSIGNED   DEFAULT '0' NOT NULL,
                price         SMALLINT           DEFAULT 0   NOT NULL,
                author        CHAR(15)           DEFAULT ''  NOT NULL,
                authorid      MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL,
                subject       CHAR(80)           DEFAULT ''  NOT NULL,
                dateline      INT UNSIGNED       DEFAULT '0' NOT NULL,
                lastpost      INT UNSIGNED       DEFAULT '0' NOT NULL,
                lastposter    CHAR(15)           DEFAULT ''  NOT NULL,
                views         INT UNSIGNED       DEFAULT '0' NOT NULL,
                replies       MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL,
                displayorder  TINYINT(1)         DEFAULT 0   NOT NULL,
                highlight     TINYINT(1)         DEFAULT 0   NOT NULL,
                digest        TINYINT(1)         DEFAULT 0   NOT NULL,
                rate          TINYINT(1)         DEFAULT 0   NOT NULL,
                special       TINYINT(1)         DEFAULT 0   NOT NULL,
                attachment    TINYINT(1)         DEFAULT 0   NOT NULL,
                moderated     TINYINT(1)         DEFAULT 0   NOT NULL,
                closed        MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL,
                stickreply    TINYINT UNSIGNED   DEFAULT '0' NOT NULL,
                recommends    SMALLINT           DEFAULT 0   NOT NULL,
                recommend_add SMALLINT           DEFAULT 0   NOT NULL,
                recommend_sub SMALLINT           DEFAULT 0   NOT NULL,
                heats         INT UNSIGNED       DEFAULT '0' NOT NULL,
                status        SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                isgroup       TINYINT(1)         DEFAULT 0   NOT NULL,
                favtimes      MEDIUMINT          DEFAULT 0   NOT NULL,
                sharetimes    MEDIUMINT          DEFAULT 0   NOT NULL,
                stamp         TINYINT            DEFAULT -1  NOT NULL,
                icon          TINYINT            DEFAULT -1  NOT NULL,
                pushedaid     MEDIUMINT          DEFAULT 0   NOT NULL,
                cover         SMALLINT           DEFAULT 0   NOT NULL,
                replycredit   SMALLINT           DEFAULT 0   NOT NULL,
                relatebytag   CHAR(255)          DEFAULT '0' NOT NULL,
                maxposition   INT UNSIGNED       DEFAULT '0' NOT NULL,
                bgcolor       CHAR(8)            DEFAULT ''  NOT NULL,
                comments      INT UNSIGNED       DEFAULT '0' NOT NULL,
                hidden        SMALLINT UNSIGNED  DEFAULT '0' NOT NULL
            ) COLLATE = utf8mb4_unicode_ci
            """
            
            cursor.execute(create_thread_table_sql)
            print("表 'dis_forum_thread' 创建成功！")
            
            # 创建索引
            print("正在创建索引...")
            thread_indexes = [
                "CREATE INDEX authorid ON dis_forum_thread (authorid)",
                "CREATE INDEX dateline ON dis_forum_thread (dateline)",
                "CREATE INDEX digest ON dis_forum_thread (digest)",
                "CREATE INDEX displayorder ON dis_forum_thread (fid, displayorder, lastpost)",
                "CREATE INDEX fid_dateline ON dis_forum_thread (fid, displayorder, dateline)",
                "CREATE INDEX heats ON dis_forum_thread (heats)",
                "CREATE INDEX isgroup ON dis_forum_thread (isgroup, lastpost)",
                "CREATE INDEX lastpost ON dis_forum_thread (lastpost)",
                "CREATE INDEX recommends ON dis_forum_thread (recommends)",
                "CREATE INDEX sortid ON dis_forum_thread (sortid)",
                "CREATE INDEX special ON dis_forum_thread (special)",
                "CREATE INDEX typeid ON dis_forum_thread (fid, typeid, displayorder, lastpost)"
            ]
            
            for index_sql in thread_indexes:
                cursor.execute(index_sql)
            
            print("所有索引创建成功！")
        else:
            print("表 'dis_forum_thread' 已存在")
        
        # 检查 dis_forum_hotreply_number 表是否存在
        print("\n检查表 'dis_forum_hotreply_number' 是否存在...")
        cursor.execute("SHOW TABLES LIKE 'dis_forum_hotreply_number'")
        result = cursor.fetchone()
        
        if not result:
            # 表不存在，创建表
            print("表 'dis_forum_hotreply_number' 不存在，正在创建...")
            
            create_hotreply_table_sql = """
            CREATE TABLE dis_forum_hotreply_number
            (
                pid     INT UNSIGNED       DEFAULT '0' NOT NULL PRIMARY KEY,
                tid     MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL,
                support SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                against SMALLINT UNSIGNED  DEFAULT '0' NOT NULL,
                total   MEDIUMINT UNSIGNED DEFAULT '0' NOT NULL
            ) COLLATE = utf8mb4_unicode_ci
            """
            
            cursor.execute(create_hotreply_table_sql)
            print("表 'dis_forum_hotreply_number' 创建成功！")
            
            # 创建索引
            print("正在创建索引...")
            cursor.execute("CREATE INDEX tid ON dis_forum_hotreply_number (tid, total)")
            print("索引创建成功！")
        else:
            print("表 'dis_forum_hotreply_number' 已存在")
        
        conn.commit()
        print("\n数据库初始化完成！")
        
    except pymysql.Error as e:
        print(f"数据库操作失败: {e}")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            cursor.close()
            conn.close()
            print("数据库连接已关闭")


if __name__ == '__main__':
    try:
        init_database()
    except Exception as e:
        print(f"初始化失败: {e}")
        exit(1)

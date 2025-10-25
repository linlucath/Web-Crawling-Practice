import re
import time
import requests
import logging
import threading
import psutil
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
from database_manipulator import insert_batch_posts, get_connection, get_missing_tids, insert_batch_threads, insert_batch_hotreply_numbers, get_max_pid
from config import config
from cookie_manager import get_browser_cookies
from logger_config import setup_logger

# -------------------- 日志配置 --------------------
# 初始化logger
logger = setup_logger(
    name='web_crawler',
    log_file='logs/crawler.log',
    level=logging.DEBUG,
    console_level=logging.INFO
)

# -------------------- 配置 --------------------
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",  # 只接受HTML和XML，不接受图片
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Referer": "https://bbs.uestc.edu.cn/forum.php?mod=viewthread&tid=2301559&extra=&page=2",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36 Edg/136.0.0.0",
    "sec-ch-ua": '"Chromium";v="136", "Microsoft Edge";v="136", "Not.A/Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"'
}

logger.info("配置信息: 请求头已设置为只接受HTML/XML内容，不下载图片和媒体文件")

# 从浏览器自动获取 cookies
# 优先从配置文件读取，如果配置文件中没有，则从浏览器读取
try:
    cookies_list = config.cookies
    if not cookies_list or len(cookies_list) == 0:
        logger.info("配置文件中未找到cookies，正在从浏览器读取...")
        cookies = get_browser_cookies('bbs.uestc.edu.cn')
        if not cookies:
            logger.error("无法从浏览器获取cookies，请确保已在浏览器中登录该网站")
            raise Exception("无法从浏览器获取cookies，请确保已在浏览器中登录该网站")
    else:
        logger.info("使用配置文件中的cookies")
        # 将 cookies 列表转换为字典格式 (name: value)
        cookies = {cookie['name']: cookie['value'] for cookie in cookies_list}
except:
    logger.warning("从配置文件读取cookies失败，尝试从浏览器读取...")
    cookies = get_browser_cookies('bbs.uestc.edu.cn')
    if not cookies:
        logger.error("无法获取cookies，请确保已在浏览器中登录 bbs.uestc.edu.cn")
        raise Exception("无法获取cookies，请确保已在浏览器中登录 bbs.uestc.edu.cn")

# 从配置文件读取爬虫参数
BASE_TID = config.crawler.get('base_tid', 2356196)
thread_count = config.crawler.get('thread_count', 2356196)
logger.info(f"爬虫配置 - BASE_TID: {BASE_TID}, thread_count: {thread_count}")

# -------------------- 并发控制与CPU监控 --------------------
# 全局并发控制信号量 - 严格限制真实并发请求数量
MAX_CONCURRENT_REQUESTS = config.crawler.get('max_concurrent_requests', 32)
request_semaphore = threading.Semaphore(MAX_CONCURRENT_REQUESTS)

# CPU自适应参数
TARGET_CPU_PERCENT = config.crawler.get('target_cpu_percent', 75)  # 目标CPU占用率
CPU_CHECK_INTERVAL = 0.5  # CPU检查间隔（秒）
last_cpu_check = {'time': 0, 'value': 0}  # 缓存CPU值避免频繁检查

def get_current_cpu():
    """获取当前CPU占用率（带缓存）"""
    current_time = time.time()
    if current_time - last_cpu_check['time'] > CPU_CHECK_INTERVAL:
        last_cpu_check['value'] = psutil.cpu_percent(interval=0.1)
        last_cpu_check['time'] = current_time
    return last_cpu_check['value']

def adaptive_sleep():
    """根据CPU占用率自适应休眠，保持CPU在目标范围内"""
    cpu = get_current_cpu()
    
    if cpu > TARGET_CPU_PERCENT + 15:  # CPU > 90% (假设目标75%)
        sleep_time = 0.3  # 过载，多休息
    elif cpu > TARGET_CPU_PERCENT + 5:  # CPU > 80%
        sleep_time = 0.1  # 接近上限，少量休息
    elif cpu > TARGET_CPU_PERCENT:  # CPU > 75%
        sleep_time = 0.02  # 达到目标，微调
    elif cpu > TARGET_CPU_PERCENT - 10:  # CPU > 65%
        sleep_time = 0.005  # 略低于目标，几乎不休息
    else:  # CPU < 65%
        sleep_time = 0  # CPU充足，无需休息
    
    if sleep_time > 0:
        time.sleep(sleep_time)

logger.info(f"并发控制 - 最大并发请求数: {MAX_CONCURRENT_REQUESTS}, 目标CPU: {TARGET_CPU_PERCENT}%")

# -------------------- 工具函数 --------------------
def make_url(tid, page):
    address = "https://bbs.uestc.edu.cn/forum.php?mod=viewthread"
    tid_str = f"{int(tid):07d}"
    return f"{address}&tid={tid_str}&extra=&page={page}"

def fetch_url_with_retry(url, headers, cookies, max_retry=5, sleep_sec=60):
    retry = 0
    while retry < max_retry:
        try:
            # 使用信号量控制并发
            with request_semaphore:
                logger.debug(f"正在请求URL: {url} (尝试 {retry + 1}/{max_retry})")
                
                # 自适应延迟 - 请求前检查CPU
                adaptive_sleep()
                
                resp = requests.get(url, headers=headers, cookies=cookies)
                if resp.status_code == 200:
                    logger.debug(f"成功获取URL: {url}")
                    
                    # 请求后再次自适应延迟
                    adaptive_sleep()
                    
                    return resp.text
                else:
                    logger.warning(f"请求失败，状态码：{resp.status_code}，URL: {url}")
                    raise Exception(f"请求失败，状态码：{resp.status_code}")
        except Exception as e:
            retry += 1
            logger.error(f"抓取 {url} 失败: {e}，第{retry}次重试，休眠{sleep_sec}秒")
            time.sleep(sleep_sec)
    logger.error(f"URL {url} 在 {max_retry} 次重试后仍然失败")
    return None

def get_max_page(soup):
    span = soup.find('span', title=re.compile(r'^共\s*\d+\s*页$'))
    if span:
        match = re.search(r'共\s*(\d+)\s*页', span['title'])
        if match:
            page_count = int(match.group(1))
            logger.debug(f"检测到页面总数: {page_count}")
            return page_count
    logger.debug("未找到页面总数信息，返回默认值1")
    return 1

def extract_post_content(soup):
    # 移除所有 class="quote" 的 div
    quotes = soup.find_all("div", class_="quote")
    for quote in quotes:
        quote.decompose()
    # 移除所有 blockquote（递归所有后代）
    blockquotes = soup.find_all("blockquote")
    for bq in blockquotes:
        bq.decompose()

    text = soup.get_text(separator="\n", strip=True)

    # 按段落分割（连续的非空行视为一段）
    paragraphs = re.split(r'\n+', text)
    filtered_paragraphs = []
    # 定义需要过滤的正则模式（整段匹配）
    update_file_patterns = [
        r"^\w+\.(png|jpg|jpeg|gif|bmp|pdf|zip|rar)$",  # 文件名
        r"^\([\d\.]+\s*[KMG]?B,\s*下载次数:\s*\d+\)$",   # (xxx KB, 下载次数: n)
        r"^下载附件$",                                  # 下载附件
        r"^保存到相册$",                                # 保存到相册
        r"^上传$",                                      # 上传
        r"^\d+\s*分钟前$",                              # 时间戳
        r"^\d{4}-\d{1,2}-\d{1,2}\s+\d{1,2}:\d{2}\s+上传$",  # 2022-3-9 10:19 上传
        r"^本帖最后由\s+.*\s+于\s+\d{4}-\d{1,2}-\d{1,2}\s+\d{1,2}:\d{2}\s+编辑$",  # 本帖最后由 匿名 于 2022-3-9 10:20 编辑
    ]
    # 单独定义补充内容的正则模式
    supplement_pattern = r"^补充内容\s*\(\d{4}-\d{1,2}-\d{1,2}\s*\d{1,2}:\d{2}\):$"
    # 合并所有模式为一个大模式，任意一个匹配即可过滤
    combined_pattern = re.compile(r"|".join(f"(?:{p})" for p in update_file_patterns + [supplement_pattern]))

    for para in paragraphs:
        para_strip = para.strip()
        # 过滤 markdown 风格引用段（整段以 > 开头）
        if para_strip.startswith(">"):
            continue
        # 只要有一个正则匹配就过滤
        if combined_pattern.fullmatch(para_strip):
            continue
        filtered_paragraphs.append(para)
    filtered_text = "\n".join(filtered_paragraphs)
    return filtered_text

def parse_posts_from_soup(soup, tid, fid, page=1, posts_per_page=20):
    """
    从soup中解析帖子信息，返回帖子列表和点赞数据列表
    :param soup: BeautifulSoup对象
    :param tid: 主题ID
    :param fid: 版块ID
    :param page: 当前页码（从1开始）
    :param posts_per_page: 每页帖子数量
    :return: (posts_list, hotreply_list)
    """
    import time as time_module
    from datetime import datetime
    
    logger.debug(f"开始解析TID={tid}的帖子内容 (第{page}页)")
    post_divs = soup.find_all('div', id=re.compile(r'^post_\d+$'))
    logger.debug(f"找到 {len(post_divs)} 个帖子div")
    posts = []
    hotreply_data = []
    # 根据页码计算起始position
    position = (page - 1) * posts_per_page
    
    # HTML解析前自适应延迟（因为BeautifulSoup比较耗CPU）
    adaptive_sleep()
    
    for post_div in post_divs:
        position += 1
        
        # 提取 pid
        pid = post_div.get('id', '').replace('post_', '')
        if not pid.isdigit():
            continue
        pid = int(pid)
        
        # 提取 author 和 authorid
        author_tag = post_div.find('a', class_='xw1', href=lambda x: x and 'mod=space&uid=' in x)
        author = author_tag.text.strip() if author_tag else "unknown"
        authorid = 0
        if author_tag and author_tag.has_attr('href'):
            uid_match = re.search(r'uid=(\d+)', author_tag['href'])
            if uid_match:
                authorid = int(uid_match.group(1))
        
        # 提取 first (是否为首帖)
        first = 1 if position == 1 else 0
        
        # 提取 subject (标题，只有首帖有标题，在 <h1 class="ts"> 中)
        subject = ""
        if first == 1:
            # 首帖的标题在整个页面的 <h1 class="ts"> 中
            h1_tag = soup.find('h1', class_='ts')
            if h1_tag:
                subject = h1_tag.get_text(strip=True)
        
        # 提取 message (帖子内容)
        post_tag = post_div.find('td', class_='t_f')
        message = extract_post_content(post_tag) if post_tag else ""
        
        # 提取 dateline (发帖时间戳)
        time_tag = post_div.find('em', id=re.compile(r'^authorposton\d+$'))
        dateline = 0
        if time_tag:
            span = time_tag.find('span', title=True)
            post_time_str = span['title'] if (span and span.has_attr('title')) else time_tag.get_text(strip=True).replace('发表于', '').strip()
            try:
                # 尝试解析时间字符串，格式如 "2024-8-4 22:48:05"
                dt = datetime.strptime(post_time_str, "%Y-%m-%d %H:%M:%S")
                dateline = int(dt.timestamp())
            except:
                dateline = int(time_module.time())
        
        # 提取点赞数据 (recommend_add 和 recommend_sub)
        recommend_add = 0
        recommend_sub = 0
        
        # 方式1: 从 em#recommendv_add_digg 提取赞成数
        like_add_tag = post_div.find('em', id='recommendv_add_digg')
        if like_add_tag and like_add_tag.text.strip().isdigit():
            recommend_add = int(like_add_tag.text.strip())
        
        # 方式2: 从 em#recommendv_sub_digg 或 recommendv_subtract 提取反对数
        like_sub_tag = post_div.find('em', id='recommendv_sub_digg')
        if not like_sub_tag:
            like_sub_tag = post_div.find('em', id='recommendv_subtract')
        if like_sub_tag and like_sub_tag.text.strip().isdigit():
            recommend_sub = int(like_sub_tag.text.strip())
        
        # 方式3: 如果上面没找到，尝试从 span 中查找
        if recommend_add == 0:
            like_tag2 = post_div.find('span', id=f'review_support_{pid}')
            if like_tag2 and like_tag2.text.strip().isdigit():
                recommend_add = int(like_tag2.text.strip())
        
        # 计算最终的 support = recommend_add - recommend_sub
        support = recommend_add - recommend_sub
        
        # 其他字段使用默认值
        useip = ""
        port = 0
        invisible = 0
        anonymous = 0
        usesig = 1
        htmlon = 0
        bbcodeoff = 2
        smileyoff = 0
        parseurloff = 0
        attachment = 0
        rate = 0
        ratetimes = 0
        status = 32
        tags = ""
        comment = 0
        replycredit = 0
        lastedit_id = 0
        
        # 构建帖子元组 (27个字段)
        post_tuple = (
            pid, fid, tid, first, author, authorid, subject, dateline,
            message, useip, port, invisible, anonymous, usesig, htmlon,
            bbcodeoff, smileyoff, parseurloff, attachment, rate, ratetimes,
            status, tags, comment, replycredit, position, lastedit_id
        )
        posts.append(post_tuple)
        
        # 如果有点赞数据，添加到hotreply_data
        if support > 0:
            hotreply_tuple = (pid, tid, support, 0, support)  # (pid, tid, support, against, total)
            hotreply_data.append(hotreply_tuple)
            logger.debug(f"PID={pid} 有 {support} 个点赞")
    
    # 解析完成后自适应延迟
    adaptive_sleep()
    
    logger.debug(f"TID={tid} 解析完成，共 {len(posts)} 个帖子，{len(hotreply_data)} 条点赞数据")
    return posts, hotreply_data

# -------------------- 主流程函数 --------------------
def get_post(tid, max_workers_per_thread=8):
    """
    获取指定tid的帖子，包括主题信息和所有回复
    :param tid: 主题ID
    :param max_workers_per_thread: 并发线程数
    """
    import time as time_module
    from datetime import datetime
    
    logger.info(f"========== 开始获取帖子 TID={tid} ==========")
    url = make_url(tid, 1)
    logger.info(f"正在获取帖子：{url}")
    html_content = fetch_url_with_retry(url, headers, cookies)
    if not html_content:
        logger.error(f"请求失败，跳过 TID={tid}")
        return
    
    soup = BeautifulSoup(html_content, 'html.parser')
    max_page = get_max_page(soup)
    logger.info(f"TID={tid} 共 {max_page} 页，开始并发抓取...")

    # 提取主题标题
    title_tag = soup.find('span', id='thread_subject')
    if not title_tag:
        logger.warning(f"TID={tid} 未找到主题标题，可能是无效帖子，跳过")
        return
    subject = title_tag.get_text(strip=True)
    logger.debug(f"主题标题: {subject}")
    
    # 提取版块ID (fid)
    fid = 25  # 默认
    
    # 提取作者信息
    first_post_div = soup.find('div', id=re.compile(r'^post_\d+$'))
    if not first_post_div:
        logger.warning(f"TID={tid} 未找到任何帖子内容，可能是无效帖子，跳过")
        return
    
    author = "unknown"
    authorid = 0
    if first_post_div:
        author_tag = first_post_div.find('a', class_='xw1', href=lambda x: x and 'mod=space&uid=' in x)
        if author_tag:
            author = author_tag.text.strip()
            if author_tag.has_attr('href'):
                uid_match = re.search(r'uid=(\d+)', author_tag['href'])
                if uid_match:
                    authorid = int(uid_match.group(1))
    logger.debug(f"作者: {author} (ID: {authorid})")
    
    # 提取发帖时间
    dateline = int(time_module.time())
    if first_post_div:
        time_tag = first_post_div.find('em', id=re.compile(r'^authorposton\d+$'))
        if time_tag:
            span = time_tag.find('span', title=True)
            post_time_str = span['title'] if (span and span.has_attr('title')) else time_tag.get_text(strip=True).replace('发表于', '').strip()
            try:
                dt = datetime.strptime(post_time_str, "%Y-%m-%d %H:%M:%S")
                dateline = int(dt.timestamp())
            except:
                pass
    
    # 提取浏览数和回复数（从 <div class="hm ptn"> 中提取）
    views = 0
    replies = 0
    hm_ptn_div = soup.find('div', class_='hm ptn')
    if hm_ptn_div:
        # 提取查看数
        spans = hm_ptn_div.find_all('span', class_='xi1')
        if len(spans) >= 1:
            views_text = spans[0].get_text(strip=True)
            if views_text.isdigit():
                views = int(views_text)
        # 提取回复数
        if len(spans) >= 2:
            replies_text = spans[1].get_text(strip=True)
            if replies_text.isdigit():
                replies = int(replies_text)
    logger.debug(f"浏览数: {views}, 回复数: {replies}")
    
    # 提取推荐数据（从首帖的 em#recommendv_add_digg 和 em#recommendv_sub_digg 中提取）
    recommend_add = 0
    recommend_sub = 0
    recommends = 0
    
    # 从首帖提取推荐数据
    add_tag = soup.find('em', id='recommendv_add_digg')
    if add_tag and add_tag.text.strip().isdigit():
        recommend_add = int(add_tag.text.strip())
    
    sub_tag = soup.find('em', id='recommendv_sub_digg')
    if sub_tag and sub_tag.text.strip().isdigit():
        recommend_sub = int(sub_tag.text.strip())
    
    # recommends 通常是净推荐数 (recommend_add - recommend_sub)
    recommends = recommend_add - recommend_sub
    logger.debug(f"推荐数: +{recommend_add} -{recommend_sub} = {recommends}")
    
    # 构建主题数据 (42个字段)
    thread_data = (
        tid,          # tid
        fid,          # fid  
        0,            # posttableid
        315,          # typeid
        0,            # sortid
        0,            # readperm
        0,            # price
        author,       # author
        authorid,     # authorid
        subject,      # subject
        dateline,     # dateline
        dateline,     # lastpost
        author,       # lastposter
        views,        # views
        replies,      # replies
        0,            # displayorder
        0,            # highlight
        0,            # digest
        0,            # rate
        0,            # special
        0,            # attachment
        0,            # moderated
        0,            # closed
        0,            # stickreply
        recommends,   # recommends
        recommend_add,# recommend_add
        recommend_sub,# recommend_sub
        0,            # heats
        32,           # status
        0,            # isgroup
        0,            # favtimes
        0,            # sharetimes
        -1,           # stamp
        -1,           # icon
        0,            # pushedaid
        0,            # cover
        0,            # replycredit
        "",           # relatebytag
        replies,      # maxposition
        "",           # bgcolor
        replies,      # comments
        0             # hidden
    )
    
    # 插入主题数据
    logger.debug(f"正在插入主题数据 TID={tid}")
    insert_batch_threads([thread_data])
    logger.info(f"主题数据插入完成 TID={tid}")

    # 并发抓取所有页面的帖子
    def fetch_page(page):
        logger.debug(f"开始抓取 TID={tid} 的第 {page} 页")
        page_url = make_url(tid, page)
        html = fetch_url_with_retry(page_url, headers, cookies)
        if not html:
            logger.warning(f"TID={tid} 第 {page} 页抓取失败")
            return [], []
        page_soup = BeautifulSoup(html, 'html.parser')
        return parse_posts_from_soup(page_soup, tid, fid, page=page)

    all_posts = []
    all_hotreply = []

    logger.info(f"开始并发抓取 TID={tid} 的所有 {max_page} 页内容，使用 {max_workers_per_thread} 个线程")
    with ThreadPoolExecutor(max_workers=max_workers_per_thread) as executor:
        results = executor.map(fetch_page, range(1, max_page + 1))
        for page_posts, page_hotreply in results:
            all_posts.extend(page_posts)
            all_hotreply.extend(page_hotreply)

    # 插入帖子数据
    if all_posts:
        logger.info(f"正在插入 {len(all_posts)} 条帖子数据 (TID={tid})")
        insert_batch_posts(all_posts)
        logger.info(f"帖子数据插入完成 (TID={tid})")
    else:
        logger.warning(f"TID={tid} 没有找到帖子数据，跳过插入")
        return
    
    # 插入点赞数据
    if all_hotreply:
        logger.info(f"正在插入 {len(all_hotreply)} 条点赞数据 (TID={tid})")
        insert_batch_hotreply_numbers(all_hotreply)
        logger.info(f"点赞数据插入完成 (TID={tid})")
    
    logger.info(f"========== TID={tid} 抓取完成 ==========")

def get_all_posts():
    logger.info(f"========== 开始批量抓取帖子 ==========")
    tid_list = [BASE_TID - i for i in range(thread_count)]
    logger.info(f"将抓取 {len(tid_list)} 个帖子，范围: {min(tid_list)} - {max(tid_list)}")
    max_workers = config.crawler.get('max_workers', 16)
    max_workers_per_thread = config.crawler.get('max_workers_per_thread', 4)
    logger.info(f"使用 {max_workers} 个并发线程")
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(get_post, tid, max_workers_per_thread) for tid in tid_list]
        for future in futures:
            future.result()
    logger.info(f"========== 批量抓取完成 ==========")

def reget_miss_post(current_tid):
    logger.info(f"========== 开始补抓缺失帖子 (current_tid={current_tid}) ==========")
    tids = get_missing_tids(current_tid)
    if not tids:
        logger.info("没有缺失的帖子需要补抓。")
        return
    logger.info(f"发现 {len(tids)} 个缺失的帖子需要补抓")
    max_workers = config.crawler.get('max_workers', 16)
    max_workers_per_thread = config.crawler.get('max_workers_per_thread', 4)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(get_post, tid, max_workers_per_thread) for tid in tids]
        for future in futures:
            try:
                future.result()
            except Exception as e:
                logger.exception(f"补抓帖子时发生异常: {e}")
    logger.info(f"========== 补抓完成 ==========")

def get_post_by_goto_pid(pid):
    """
    通过 goto 链接获取帖子所属的 tid，然后抓取整个帖子
    :param pid: 帖子ID
    :return: 成功返回 tid，失败返回 None
    """
    goto_url = f"https://bbs.uestc.edu.cn/forum.php?mod=redirect&goto=findpost&pid={pid}&ptid=0"
    logger.debug(f"正在访问 goto 链接: {goto_url}")
    
    try:
        # 使用 allow_redirects=False 来获取重定向的目标URL
        resp = requests.get(goto_url, headers=headers, cookies=cookies, allow_redirects=True, timeout=10)
        
        if resp.status_code == 200:
            # 解析最终URL以获取tid
            final_url = resp.url
            logger.debug(f"重定向到: {final_url}")
            
            # 从URL中提取tid，格式如: https://bbs.uestc.edu.cn/forum.php?mod=viewthread&tid=2356196&...
            tid_match = re.search(r'tid=(\d+)', final_url)
            if tid_match:
                tid = int(tid_match.group(1))
                logger.info(f"PID={pid} 属于 TID={tid}，开始抓取该主题")
                
                # 抓取整个主题
                get_post(tid, max_workers_per_thread=8)
                return tid
            else:
                logger.warning(f"PID={pid} 无法从重定向URL中提取tid: {final_url}")
                return None
        else:
            logger.warning(f"PID={pid} 访问失败，状态码: {resp.status_code}")
            return None
            
    except Exception as e:
        logger.debug(f"PID={pid} 访问失败或不存在: {e}")
        return None

def auto_update():
    """
    自动更新功能：从数据库中获取最大的pid，不断尝试获取最新的帖子
    顺序扫描 [latest_pid+1, latest_pid+100] 范围
    - 如果 latest_pid+1 存在，爬取后 latest_pid 递增 1
    - 如果 latest_pid+1 不存在，继续检查后面的 PID
    - 如果整个范围都没有帖子，等待 60 秒后重试
    单线程执行以避免混乱
    """
    logger.info("========== 开始自动更新模式 ==========")
    
    # 获取初始的 latest_pid
    latest_pid = get_max_pid()
    logger.info(f"初始数据库最大 PID: {latest_pid}")
    
    if latest_pid == 0:
        logger.warning("数据库中没有帖子数据，请先运行初始化抓取")
        logger.info("将从 PID=1 开始扫描...")
        latest_pid = 0
    
    while True:
        # 检查 latest_pid+1 是否存在
        next_pid = latest_pid + 1
        logger.info(f"检查 PID={next_pid} 是否存在...")
        
        tid = get_post_by_goto_pid(next_pid)
        
        if tid:
            # latest_pid+1 存在，爬取成功
            logger.info(f"✓ PID={next_pid} 存在 (TID={tid})，latest_pid 更新: {latest_pid} -> {next_pid}")
            latest_pid = next_pid
            # 短暂休息后继续检查下一个
            time.sleep(2)
        else:
            # latest_pid+1 不存在，检查后面的 PID 范围
            logger.info(f"✗ PID={next_pid} 不存在，开始检查后续范围...")
            
            found_any = False
            scan_start = latest_pid + 2
            scan_end = latest_pid + 100
            
            logger.info(f"扫描范围: [{scan_start}, {scan_end}]")
            
            for pid in range(scan_start, scan_end + 1):
                logger.debug(f"检查 PID={pid}...")
                tid = get_post_by_goto_pid(pid)
                
                if tid:
                    found_any = True
                    logger.info(f"✓ 在 PID={pid} 发现帖子 (TID={tid})")
                    # 不更新 latest_pid，因为 latest_pid+1 还不存在
                    break
                
                # 每检查10个PID休息一下
                if (pid - scan_start + 1) % 10 == 0:
                    logger.debug(f"已检查 {pid - scan_start + 1} 个PID，休息2秒...")
                    time.sleep(2)
            
            if not found_any:
                # 整个范围都没有找到新帖子
                logger.info(f"范围 [{next_pid}, {scan_end}] 内未发现新帖子")
                logger.info("等待 60 秒后重新检查...")
                time.sleep(60)
            else:
                # 找到了后面的帖子，说明可能很快会有新帖
                logger.info("发现后续有帖子，5秒后重新检查 latest_pid+1...")
                time.sleep(5)

# -------------------- 入口 --------------------
if __name__ == "__main__":
    logger.info("========== 爬虫程序启动 ==========")
    try:
        # 使用说明：
        # 1. get_all_posts() - 批量抓取帖子
        # 2. reget_miss_post(BASE_TID - 1) - 补抓缺失的帖子
        # 3. auto_update() - 自动更新模式，持续监控新帖
        
        # reget_miss_post(BASE_TID - 1)  # 补抓缺失的帖子
        get_all_posts()  # 批量抓取
        # auto_update()  # 自动更新模式
        
        logger.info("========== 爬虫程序正常结束 ==========")
    except Exception as e:
        logger.exception(f"程序异常退出: {e}")
        raise

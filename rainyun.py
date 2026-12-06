import logging
import os
import random
import time
import sys
import threading
import json
import hashlib
import re
import subprocess
from datetime import datetime, timedelta

selenium_modules = None

def import_selenium_modules():
    global selenium_modules
    if selenium_modules is None:
        from selenium import webdriver
        from selenium.webdriver import ActionChains
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.chrome.webdriver import WebDriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.wait import WebDriverWait
        from selenium.common import TimeoutException
        
        selenium_modules = {
            'webdriver': webdriver,
            'ActionChains': ActionChains,
            'Options': Options,
            'Service': Service,
            'WebDriver': WebDriver,
            'By': By,
            'EC': EC,
            'WebDriverWait': WebDriverWait,
            'TimeoutException': TimeoutException
        }
    return selenium_modules

def unload_selenium_modules():
    global selenium_modules
    if selenium_modules is not None:
        modules_to_remove = [
            'selenium',
            'selenium.webdriver',
            'selenium.webdriver.chrome',
            'selenium.webdriver.chrome.options',
            'selenium.webdriver.chrome.service',
            'selenium.webdriver.chrome.webdriver',
            'selenium.webdriver.common',
            'selenium.webdriver.common.by',
            'selenium.webdriver.support',
            'selenium.webdriver.support.expected_conditions',
            'selenium.webdriver.support.wait',
            'selenium.common'
        ]
        
        for module in modules_to_remove:
            if module in sys.modules:
                del sys.modules[module]
        
        selenium_modules = None

def setup_sigchld_handler():
    import signal
    
    def sigchld_handler(signum, frame):
        while True:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
                if pid == 0:
                    break
            except ChildProcessError:
                break
            except Exception:
                break
    
    if os.name == 'posix':
        signal.signal(signal.SIGCHLD, sigchld_handler)
        logger.info("已设置子进程自动回收机制")

def cleanup_zombie_processes():
    try:
        if os.name == 'posix':
            try:
                result = subprocess.run(['pgrep', '-f', 'chrome|chromedriver'], 
                                      capture_output=True, text=True, timeout=5)
                if result.stdout:
                    pids = result.stdout.strip().split('\n')
                    zombie_count = 0
                    
                    for pid in pids:
                        if pid:
                            try:
                                stat_result = subprocess.run(['ps', '-p', pid, '-o', 'stat='], 
                                                           capture_output=True, text=True, timeout=2)
                                if 'Z' in stat_result.stdout:
                                    zombie_count += 1
                            except:
                                pass
                    
                    if zombie_count > 0:
                        logger.info(f"检测到 {zombie_count} 个僵尸进程")
                        subprocess.run(['pkill', '-9', '-f', 'chrome.*--type='], 
                                     timeout=5, stderr=subprocess.DEVNULL)
            except:
                pass
    except Exception as e:
        logger.debug(f"僵尸进程清理失败: {e}")

def get_random_user_agent(account_id: str) -> str:
    import datetime
    base_date = datetime.date(2022, 3, 29)
    base_version = 100
    days_diff = (datetime.date.today() - base_date).days
    current_ver = base_version + (days_diff // 32)
    
    user_agents = [
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver}.0.0.0 Safari/537.36",
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver-1}.0.0.0 Safari/537.36",
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver-2}.0.0.0 Safari/537.36",
    ]
    
    account_hash = hashlib.md5(account_id.encode()).hexdigest()
    seed = int(account_hash[:8], 16)
    rng = random.Random(seed)
    return rng.choice(user_agents)

def generate_fingerprint_script(account_id: str):
    account_hash = hashlib.md5(account_id.encode()).hexdigest()
    seed = int(account_hash[:8], 16)
    rng = random.Random(seed)
    
    webgl_vendors = [
        ("Intel Inc.", "Intel Iris Xe Graphics"),
        ("Intel Inc.", "Intel UHD Graphics 770"),
        ("NVIDIA Corporation", "NVIDIA GeForce RTX 4070/PCIe/SSE2"),
        ("NVIDIA Corporation", "NVIDIA GeForce RTX 3060/PCIe/SSE2"),
        ("AMD", "AMD Radeon RX 7800 XT"),
    ]
    vendor, renderer = rng.choice(webgl_vendors)
    
    hardware_concurrency = rng.choice([4, 6, 8, 12, 16])
    device_memory = rng.choice([8, 16, 32])
    languages = [["zh-CN", "zh"], ["zh-CN", "en-US"]]
    language = rng.choice(languages)
    canvas_noise_seed = rng.randint(1, 1000000)
    audio_noise = rng.uniform(0.00001, 0.0001)
    plugins_length = rng.randint(0, 5)
    
    fingerprint_script = f"""
    (function() {{
        'use strict';
        
        const getParameterProxyHandler = {{
            apply: function(target, thisArg, args) {{
                const param = args[0];
                if (param === 37445) return '{vendor}';
                if (param === 37446) return '{renderer}';
                return Reflect.apply(target, thisArg, args);
            }}
        }};
        
        try {{
            const originalGetParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = new Proxy(originalGetParameter, getParameterProxyHandler);
        }} catch(e) {{}}
        
        try {{
            const originalGetParameter2 = WebGL2RenderingContext.prototype.getParameter;
            WebGL2RenderingContext.prototype.getParameter = new Proxy(originalGetParameter2, getParameterProxyHandler);
        }} catch(e) {{}}
        
        const noiseSeed = {canvas_noise_seed};
        function seededRandom(seed) {{
            const x = Math.sin(seed) * 10000;
            return x - Math.floor(x);
        }}
        
        const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
        HTMLCanvasElement.prototype.toDataURL = function(type, quality) {{
            const canvas = this;
            const ctx = canvas.getContext('2d');
            if (ctx) {{
                const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                const data = imageData.data;
                for (let i = 0; i < data.length; i += 4) {{
                    if (seededRandom(noiseSeed + i) < 0.01) {{
                        data[i] = data[i] ^ 1;
                        data[i+1] = data[i+1] ^ 1;
                    }}
                }}
                ctx.putImageData(imageData, 0, 0);
            }}
            return originalToDataURL.apply(this, arguments);
        }};
        
        const audioNoise = {audio_noise};
        if (window.OfflineAudioContext) {{
            const originalGetChannelData = AudioBuffer.prototype.getChannelData;
            AudioBuffer.prototype.getChannelData = function(channel) {{
                const result = originalGetChannelData.call(this, channel);
                for (let i = 0; i < result.length; i += 100) {{
                    const noise = Math.sin({canvas_noise_seed} + i) * audioNoise;
                    result[i] = result[i] + noise;
                }}
                return result;
            }};
        }}
        
        Object.defineProperty(navigator, 'hardwareConcurrency', {{ get: () => {hardware_concurrency} }});
        Object.defineProperty(navigator, 'deviceMemory', {{ get: () => {device_memory} }});
        Object.defineProperty(navigator, 'languages', {{ get: () => {language} }});
        Object.defineProperty(navigator, 'language', {{ get: () => '{language[0]}' }});
        Object.defineProperty(navigator, 'plugins', {{
            get: () => {{
                return {{ length: {plugins_length}, item: () => null, namedItem: () => null, refresh: () => {{}}, [Symbol.iterator]: function* () {{}} }};
            }}
        }});
        Object.defineProperty(navigator, 'webdriver', {{ get: () => undefined }});
        window.chrome = {{ runtime: {{}}, loadTimes: function() {{}}, csi: function() {{}}, app: {{}} }};
    }})();
    """
    return fingerprint_script

def init_selenium(account_id: str, proxy: str = None):
    modules = import_selenium_modules()
    webdriver = modules['webdriver']
    Options = modules['Options']
    Service = modules['Service']
    
    ops = Options()
    ops.add_argument("--no-sandbox")
    ops.add_argument("--disable-dev-shm-usage")
    ops.add_argument("--disable-extensions")
    ops.add_argument("--disable-plugins")
    
    if proxy:
        ops.add_argument(f"--proxy-server=http://{proxy}")
        logger.info(f"浏览器已配置代理: {proxy}")
    
    user_agent = get_random_user_agent(account_id)
    ops.add_argument(f"--user-agent={user_agent}")
    logger.info(f"使用 User-Agent: {user_agent[:50]}...")
    
    if debug:
        ops.add_experimental_option("detach", True)
    
    ops.add_argument("--window-size=1920,1080")
    
    if linux:
        ops.add_argument("--headless")
        ops.add_argument("--disable-gpu")
        chromedriver_path = "/usr/bin/chromedriver"
            ops.add_argument("--headless=new")
        chromedriver_path = None
        for path in ("/usr/local/bin/chromedriver", "/usr/bin/chromedriver"):
            if os.path.exists(path):
                chromedriver_path = path
                break
        
        if os.path.exists(chromedriver_path):
            logger.info(f"使用 Docker 镜像的 ChromeDriver: {chromedriver_path}")
            service = Service(chromedriver_path)
        else:
            logger.info("使用 Selenium Manager 自动管理 ChromeDriver")
            service = Service()
        
        return webdriver.Chrome(service=service, options=ops)
    else:
        service = Service()
        return webdriver.Chrome(service=service, options=ops)

def dismiss_modal_confirm(driver, timeout):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    EC = modules['EC']
    By = modules['By']
    TimeoutException = modules['TimeoutException']

    wait = WebDriverWait(driver, min(timeout, 5))
    try:
        confirm = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//footer[contains(@id,'modal') and contains(@id,'footer')]//button[contains(normalize-space(.), '确认')]")
            )
        )
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", confirm)
        except Exception:
            pass
        time.sleep(0.2)
        confirm.click()
        logger.info("已关闭弹窗：确认")
        time.sleep(0.5)
        return True
    except TimeoutException:
        return False
    except Exception:
        try:
            confirm = driver.find_element(By.XPATH, "//button[contains(normalize-space(.), '确认') and contains(@class,'btn')]")
            driver.execute_script("arguments[0].click();", confirm)
            logger.info("已关闭弹窗：确认")
            time.sleep(0.5)
            return True
        except Exception:
            return False

def wait_captcha_or_modal(driver, timeout):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    EC = modules['EC']
    By = modules['By']
    TimeoutException = modules['TimeoutException']

    def find_visible_tcaptcha_iframe():
        try:
            iframes = driver.find_elements(By.CSS_SELECTOR, "iframe[id^='tcaptcha_iframe']")
        except Exception:
            return None
        for fr in iframes:
            try:
                if fr.is_displayed() and fr.size.get("width", 0) > 0 and fr.size.get("height", 0) > 0:
                    return fr
            except Exception:
                continue
        return None

    end_time = time.time() + min(timeout, 8)
    while time.time() < end_time:
        if dismiss_modal_confirm(driver, timeout):
            return "modal"
        try:
            iframe = find_visible_tcaptcha_iframe()
            if iframe:
                return "captcha"
        except Exception:
            pass
        time.sleep(0.3)
    return "none"

def save_cookies(driver, account_id):
    if not account_id:
        return
    os.makedirs("temp/cookies", exist_ok=True)
    account_hash = hashlib.md5(account_id.encode()).hexdigest()[:16]
    cookie_path = os.path.join("temp", "cookies", f"{account_hash}.json")
    
    try:
        cookies = driver.get_cookies()
        with open(cookie_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False)
        logger.info("Cookie 已保存到本地")
    except Exception as e:
        logger.warning(f"保存 Cookie 失败: {e}")

def load_cookies(driver, account_id):
    if not account_id:
        return False
    account_hash = hashlib.md5(account_id.encode()).hexdigest()[:16]
    cookie_path = os.path.join("temp", "cookies", f"{account_hash}.json")
    
    if not os.path.exists(cookie_path):
        logger.info("未找到本地 Cookie，将使用账号密码登录")
        return False
    
    try:
        with open(cookie_path, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
        
        driver.get("https://app.rainyun.com/")
        time.sleep(1)
        
        for cookie in cookies:
            if 'expiry' in cookie:
                cookie['expiry'] = int(cookie['expiry'])
            try:
                driver.add_cookie(cookie)
            except Exception:
                pass
        
        logger.info("已加载本地 Cookie")
        return True
    except Exception as e:
        logger.warning(f"加载 Cookie 失败: {e}")
        return False

def process_captcha(driver, wait):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.wait import WebDriverWait
    from selenium.common.exceptions import TimeoutException
    import ICR
    
    try:
        wait.until(EC.presence_of_element_located((By.ID, "slideBg")))
    except TimeoutException:
        logger.info("未检测到可处理验证码内容，跳过验证码处理")
        return

    download_captcha_img(driver, wait)
    
    positions = ICR.find_part_positions("temp/captcha.jpg", "temp/sprite.jpg", 'template')
    
    if positions:
        logger.info(f"识别到 {len(positions)} 个图案位置")
        
        for i, (x, y) in enumerate(positions):
            logger.info(f"图案 {i + 1} 位于 ({int(x)}, {int(y)})")
            slideBg = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="slideBg"]')))
            style = slideBg.get_attribute("style")
            
            import re
            bg_width = float(re.search(r'width:\s*([\d.]+)px', style).group(1))
            bg_height = float(re.search(r'height:\s*([\d.]+)px', style).group(1))
            
            import cv2
            captcha = cv2.imread("temp/captcha.jpg")
            raw_w, raw_h = captcha.shape[1], captcha.shape[0]
            
            final_x = int(x / raw_w * bg_width - bg_width / 2)
            final_y = int(y / raw_h * bg_height - bg_height / 2)
            
            from selenium.webdriver import ActionChains
            ActionChains(driver).move_to_element_with_offset(slideBg, final_x, final_y).click().perform()
        
        confirm = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="tcStatus"]/div[2]/div[2]/div/div')))
        logger.info("提交验证码")
        confirm.click()
        time.sleep(5)
        result = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="tcOperation"]')))
        if result.get_attribute("class") == 'tc-opera pointer show-success':
            logger.info("验证码通过")
            return
        else:
            logger.error("验证码未通过，正在重试")
    else:
        logger.error("验证码识别失败，正在重试")
    
    reload = driver.find_element(By.XPATH, '//*[@id="reload"]')
    time.sleep(5)
    reload.click()
    time.sleep(5)
    process_captcha(driver, wait)

def download_captcha_img(driver, wait):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.wait import WebDriverWait
    
    if os.path.exists("temp"):
        for filename in os.listdir("temp"):
            file_path = os.path.join("temp", filename)
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.remove(file_path)
    
    try:
        current_ua = driver.execute_script("return navigator.userAgent;")
    except Exception:
        current_ua = None
    
    slideBg = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="slideBg"]')))
    img1_style = slideBg.get_attribute("style")
    img1_url = get_url_from_style(img1_style)
    logger.info("开始下载验证码图片(1): " + img1_url)
    download_image(img1_url, "captcha.jpg", user_agent=current_ua)
    
    sprite = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="instruction"]/div/img')))
    img2_url = sprite.get_attribute("src")
    logger.info("开始下载验证码图片(2): " + img2_url)
    download_image(img2_url, "sprite.jpg", user_agent=current_ua)

def download_image(url, filename, user_agent=None):
    import requests
    
    os.makedirs("temp", exist_ok=True)
    
    headers = {}
    if user_agent:
        headers['User-Agent'] = user_agent
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            path = os.path.join("temp", filename)
            with open(path, "wb") as f:
                f.write(response.content)
            return True
        else:
            logger.error(f"下载图片失败！状态码: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"下载图片异常: {e}")
        return False

def get_url_from_style(style):
    import re
    return re.search(r'url\(["\']?(.*?)["\']?\)', style).group(1)

def capture_page_message(driver):
    """提取页面上的错误提示，便于定位登录失败原因"""
    selectors = [
        ".el-message__content",
        ".el-notification__content",
        ".ant-message-notice-content",
        "[class*='toast']",
        "[class*='Toast']",
        "[class*='message']",
    ]
    By = import_selenium_modules()['By']
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
        except Exception:
            continue
        for el in elements:
            try:
                if el.is_displayed():
                    text = el.text.strip()
                    if text:
                        return text
            except Exception:
                continue

    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return ""

    keywords = ("错误", "失败", "频繁", "锁定", "不正确", "无效", "过期")
    for line in body_text.splitlines():
        line = line.strip()
        if line and len(line) <= 60 and any(k in line for k in keywords):
            return line
    return ""

def find_reward_button(driver, By, timeout):
    """查找“每日签到”入口按钮，优先使用页面固定 class"""
    end_time = time.time() + min(max(timeout, 5), 10)
    while time.time() < end_time:
        try:
            for el in driver.find_elements(By.CSS_SELECTOR, "button.daily-check-in-task"):
                if el.is_displayed():
                    return el
        except Exception:
            pass
        for xpath in (
            "//button[contains(@class,'daily-check-in-task')]",
            "//*[contains(normalize-space(.),'每日签到')][self::button or self::a]",
        ):
            try:
                for el in driver.find_elements(By.XPATH, xpath):
                    if el.is_displayed():
                        return el
            except Exception:
                continue
        time.sleep(0.5)
    return None

def read_points(driver, By):
    """读取当前积分，兼容页面结构变化"""
    xpaths = [
        '//*[@id="app"]/div[1]/div[3]/div[2]/div/div/div[2]/div[1]/div[1]/div/p/div/h3',
        "//h3[contains(@class,'point')]",
        "//*[contains(@class,'point')]//h3",
    ]
    for xpath in xpaths:
        try:
            raw = driver.find_element(By.XPATH, xpath).get_attribute("textContent") or ""
        except Exception:
            continue
        digits = re.findall(r'\d+', raw)
        if digits:
            return int(''.join(digits))

    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return None
    for pattern in (r'积分[^\d]{0,12}([\d,]+)', r'([\d,]+)\s*积分'):
        match = re.search(pattern, body_text)
        if match:
            digits = re.findall(r'\d+', match.group(1))
            if digits:
                return int(''.join(digits))
    return None

def get_checkin_state(driver, By):
    """读取签到弹窗真实状态，返回 (标题, 状态文案)；弹窗未打开时为空字符串"""
    title = ""
    status = ""
    for selector, key in (
        (".daily-check-in__title", "title"),
        (".daily-check-in__status", "status"),
    ):
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
        except Exception:
            elements = []
        for el in elements:
            try:
                if not el.is_displayed():
                    continue
                text = (el.text or "").strip()
                if not text:
                    continue
                if key == "title":
                    title = text
                else:
                    status = text
                break
            except Exception:
                continue
    return title, status

def get_task_button_text(driver, By):
    """读取“每日签到”入口按钮文字（含“去签到/已完成”徽标）"""
    try:
        elements = driver.find_elements(By.CSS_SELECTOR, "button.daily-check-in-task")
    except Exception:
        elements = []
    for el in elements:
        try:
            if el.is_displayed():
                return (el.text or "").strip()
        except Exception:
            continue
    return ""

        } catch (_) {}
    };
    document.addEventListener('solve', function(e){
        try {
            window.__capEvents.push({type: 'solve', ts: Date.now(), detail: JSON.parse(JSON.stringify(e.detail || {}))});
        } catch (_) {
            window.__capEvents.push({type: 'solve', ts: Date.now(), raw: String(e.detail)});
        }
    }, true);
    document.addEventListener('error', function(e){
        try {
            const d = e.detail || {};
            if (d && d.isCap) {
                window.__capEvents.push({type: 'error', ts: Date.now(), code: d.code || '', message: d.message || '', raw: JSON.stringify(d)});
            }
        } catch (_) {}
    }, true);
    const interesting = function(u){
        return /cap\\.rainyun\\.cn|reward|cap_token|tasks/i.test(String(u || ''));
    };
    const origFetch = window.fetch;
    if (typeof origFetch === 'function') {
        window.fetch = function(input, init){
            const url = (typeof input === 'string') ? input : ((input && input.url) || '');
            const p = origFetch.apply(this, arguments);
            if (interesting(url)) {
                p.then(function(r){
                    r.clone().text().then(function(t){
                        window.__netLogPush({kind: 'fetch', url: url, status: r.status, body: String(t).slice(0, 1500)});
                    }, function(){});
                }, function(err){
                    window.__netLogPush({kind: 'fetch', url: url, error: String(err)});
                });
            }
            return p;
        };
    }
    const origOpen = XMLHttpRequest.prototype.open;
    const origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function(method, url){
        this.__capUrl = url;
        this.__capMethod = method;
        return origOpen.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function(body){
        if (interesting(this.__capUrl)) {
            const self = this;
            this.addEventListener('loadend', function(){
                window.__netLogPush({
                    kind: 'xhr',
                    method: self.__capMethod,
                    url: self.__capUrl,
                    status: self.status,
                    body: String(self.responseText || '').slice(0, 1500)
                });
            });
        }
        return origSend.apply(this, arguments);
    };
})();
"""

def install_cap_diagnostics(driver):
    try:
        driver.execute_script(CAP_DIAG_SCRIPT)
    except Exception:
        pass

def collect_cap_diagnostics(driver):
    """收集 Cap 事件 / 关键网络响应 / toast 文案，用于定位验证失败原因"""
    result = {"cap_events": [], "net": [], "toast": []}
    try:
        data = driver.execute_script(
            "return {cap: window.__capEvents || [], net: window.__netLog || []};")
        if isinstance(data, dict):
            result["cap_events"] = data.get("cap") or []
            result["net"] = data.get("net") or []
    except Exception:
        pass
    try:
        toast = driver.execute_script("""
            const nodes = document.querySelectorAll('.toast-body, .b-toast, [role=alert], .toast');
            return Array.from(nodes).map(n => (n.innerText || '').trim()).filter(t => t).slice(0, 6);
        """)
        if isinstance(toast, list):
            result["toast"] = toast
    except Exception:
        pass
    return result

def _cap_attach_listeners(driver):
    """直接在 cap-widget 元素上监听 solve/error（事件可能不冒泡到 document）"""
    try:
        driver.execute_script("""
            const w = document.querySelector('cap-widget');
            if (!w || w.__capHooked) return;
            w.__capHooked = true;
            window.__capEvents = window.__capEvents || [];
            w.addEventListener('solve', e => {
                try { window.__capEvents.push({type: 'solve', ts: Date.now(), detail: JSON.parse(JSON.stringify(e.detail || {}))}); }
                catch (_) {}
            });
            w.addEventListener('error', e => {
                try {
                    const d = e.detail || {};
                    window.__capEvents.push({type: 'error', ts: Date.now(), code: d.code || '', message: d.message || '', raw: JSON.stringify(d)});
                } catch (_) {}
            });
        """)
    except Exception:
        pass

def _cap_checkbox_point(driver):
    """获取验证复选框在视口中的中心坐标"""
    try:
        return driver.execute_script("""
            const w = document.querySelector('cap-widget');
            if (!w || !w.shadowRoot) return null;
            const b = w.shadowRoot.querySelector('.captcha-trigger')
                   || w.shadowRoot.querySelector('.checkbox')
                   || w.shadowRoot.querySelector('.captcha');
            if (!b) return null;
            const r = b.getBoundingClientRect();
            if (!r || r.width <= 0 || r.height <= 0) return null;
            return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2)};
        """)
    except Exception:
        return None

def _cap_human_click(driver):
    """用 CDP 派发真实鼠标事件完成点击，产生 trusted 事件与行为轨迹"""
    pt = _cap_checkbox_point(driver)
    if not pt:
        return False
    x, y = pt["x"], pt["y"]
    try:
        start_x = max(1, x - random.randint(260, 420))
        start_y = max(1, y - random.randint(140, 260))
        steps = random.randint(5, 8)
        for i in range(1, steps + 1):
            t = i / steps
            driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseMoved",
                "x": int(start_x + (x - start_x) * t + random.uniform(-3, 3)),
                "y": int(start_y + (y - start_y) * t + random.uniform(-3, 3)),
                "button": "none", "buttons": 0, "pointerType": "mouse",
            })
            time.sleep(random.uniform(0.05, 0.14))
        time.sleep(random.uniform(0.12, 0.35))
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mouseMoved", "x": x, "y": y,
            "button": "none", "buttons": 0, "pointerType": "mouse",
        })
        time.sleep(random.uniform(0.08, 0.2))
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": x, "y": y, "button": "left",
            "buttons": 1, "clickCount": 1, "pointerType": "mouse",
        })
        time.sleep(random.uniform(0.04, 0.09))
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": x, "y": y, "button": "left",
            "buttons": 0, "clickCount": 1, "pointerType": "mouse",
        })
        return True
    except Exception:
        return False

def _cap_human_jitter(driver):
    """验证过程中产生轻微鼠标移动，模拟真人行为"""
    try:
        pt = _cap_checkbox_point(driver)
        if not pt:
            return
        driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
            "type": "mouseMoved",
            "x": max(1, pt["x"] + random.randint(-6, 6)),
            "y": max(1, pt["y"] + random.randint(-6, 6)),
            "button": "none", "buttons": 0, "pointerType": "mouse",
        })
    except Exception:
        pass

def solve_cap_captcha(driver, logger_adapter, timeout=45):
    """自动完成 Cap.js 人机验证，返回 (是否成功, 说明)。

    成功必须有明确凭证（solve 事件 token / widget token / data-state=done）；
    组件消失不再视为成功。
    """
    deadline = time.time() + timeout
    first_click_at = time.time() + random.uniform(1.5, 3.0)
    last_click = 0.0
    clicks = 0
    last_state = ""

    # 点击前先产生一段自然的鼠标轨迹（Cap 会采集行为标记）
    warm_end = time.time() + random.uniform(0.8, 1.6)
    while time.time() < warm_end:
        _cap_human_jitter(driver)
        time.sleep(random.uniform(0.15, 0.35))

    # 只关注本轮验证产生的事件，避免上一轮的 error 事件误判
    try:
        driver.execute_script("window.__capSince = Date.now();")
    except Exception:
        pass

    while time.time() < deadline:
        _cap_attach_listeners(driver)
        try:
            info = driver.execute_script("""
                const w = document.querySelector('cap-widget');
                const since = window.__capSince || 0;
                const events = (window.__capEvents || []).filter(e => (e.ts || 0) >= since);
                const solveEvent = events.filter(e => e.type === 'solve').pop();
                const errorEvent = events.filter(e => e.type === 'error').pop();
                if (!w) {
                    return {present: false, solve: solveEvent || null, error: errorEvent || null};
                }
                const sr = w.shadowRoot;
                const captcha = sr ? sr.querySelector('.captcha') : null;
                let label = '';
                try {
                    const el = sr ? sr.querySelector('.label.active, .label') : null;
                    label = el ? (el.innerText || '').trim() : '';
                } catch (_) {}
                return {
                    present: true,
                    state: captcha ? (captcha.getAttribute('data-state') || '') : '',
                    label: label,
                    token: w.token || w.tokenValue || '',
                    solve: solveEvent || null,
                    error: errorEvent || null
                };
            """)
        except Exception:
            info = None

        if not info:
            time.sleep(1)
            continue

        solve_event = info.get("solve") or None
        error_event = info.get("error") or None
        state = (info.get("state") or "").lower()

        if solve_event:
            detail_obj = solve_event.get("detail")
            if isinstance(detail_obj, dict) and detail_obj.get("token"):
                logger_adapter.info("人机验证已通过，获得验证凭证")
                return True, "solve"
        if error_event:
            code = error_event.get("code") or "unknown"
            message = error_event.get("message") or ""
            return False, f"cap_error: {code} {message}".strip()
        if info.get("token"):
            return True, "token"
        if state in ("done", "solved", "success", "verified"):
            return True, f"state={state}"

        if state != last_state and state:
            last_state = state
            logger_adapter.info(f"人机验证组件状态: {state}")

        if not info.get("present"):
            return False, "cap_widget_disappeared_without_token"

        now = time.time()
        # 仅在空闲态点击；验证进行中重复点击会中断当前挑战
        idle = state in ("", "idle")
        if idle and clicks < 2 and now >= first_click_at and now - last_click >= 25:
            clicked = _cap_human_click(driver)
            if not clicked:
                try:
                    clicked = driver.execute_script("""
                        const w = document.querySelector('cap-widget');
                        if (!w || !w.shadowRoot) return false;
                        const box = w.shadowRoot.querySelector('.captcha-trigger')
                                 || w.shadowRoot.querySelector('.checkbox')
                                 || w.shadowRoot.querySelector('.captcha');
                        if (!box) return false;
                        box.click();
                        return true;
                    """)
                except Exception:
                    clicked = False
            if clicked:
                clicks += 1
                last_click = now
                logger_adapter.info(f"已点击人机验证（第 {clicks} 次）")

        _cap_human_jitter(driver)
        time.sleep(1)

    return False, "cap_timeout"

def claim_daily_reward(driver, By, logger_adapter, timeout=90):
    """在“每日签到”弹窗内选择 500 积分并完成人机验证，返回 (是否成功, 说明)"""
    install_cap_diagnostics(driver)

    deadline = time.time() + 15
    title, status = "", ""
    while time.time() < deadline:
        title, status = get_checkin_state(driver, By)
        if title:
            break
        time.sleep(0.5)

    if not title:
        return False, "签到弹窗未打开"

    logger_adapter.info(f"签到弹窗状态: [{title}] [{status}]")
    if "今日已签到" in title or "已领取" in status:
        return True, status or title

    deadline = time.time() + max(timeout, 30)
    reward_clicks = 0
    cap_rounds = 0
    last_open = 0.0
    last_problem = ""

    while time.time() < deadline:
        title, status = get_checkin_state(driver, By)
        if "今日已签到" in title or "已领取" in status:
            return True, status or title

        if not title:
            # 弹窗已关闭时，用入口卡片状态兜底
            btn_text = get_task_button_text(driver, By)
            if "已完成" in btn_text:
                return True, btn_text
            # 验证失败后弹窗可能被关闭，重新打开继续尝试
            if time.time() - last_open >= 5:
                try:
                    entry = driver.find_element(
                        By.CSS_SELECTOR, "button.daily-check-in-task")
                    driver.execute_script("arguments[0].click();", entry)
                    last_open = time.time()
                    logger_adapter.info("签到弹窗已关闭，重新打开")
                    time.sleep(1.5)
                    continue
                except Exception:
                    pass

        # 1. 人机验证优先
        try:
            has_cap = driver.execute_script("return !!document.querySelector('cap-widget');")
        except Exception:
            has_cap = False
        if has_cap:
            cap_rounds += 1
            logger_adapter.info(f"检测到人机验证（第 {cap_rounds} 轮），尝试自动完成")
            solved, detail = solve_cap_captcha(driver, logger_adapter, timeout=60)
            logger_adapter.info(f"人机验证结果: {solved} ({detail})")
            if not solved:
                diag = collect_cap_diagnostics(driver)
                logger_adapter.warning(f"人机验证诊断: {json.dumps(diag, ensure_ascii=False)[:2000]}")
                last_problem = detail
                if any(k in detail for k in ("instr", "csp", "automated", "blocked")):
                    return False, f"人机验证被拦截: {detail}"
            else:
                # 验证已通过，等待应用提交签到结果（标题/状态变化或弹窗关闭）
                wait_end = time.time() + 10
                while time.time() < wait_end:
                    t2, s2 = get_checkin_state(driver, By)
                    if "今日已签到" in t2 or "已领取" in s2:
                        return True, s2 or t2
                    if not t2:
                        btn_text = get_task_button_text(driver, By)
                        if "已完成" in btn_text:
                            return True, btn_text
                    time.sleep(0.5)
                diag = collect_cap_diagnostics(driver)
                logger_adapter.warning(
                    f"验证通过但签到未生效，诊断: {json.dumps(diag, ensure_ascii=False)[:2000]}")
                last_problem = "验证通过但签到未生效"
            time.sleep(1)
            continue

        # 2. 选择“500 积分”奖励
        if "选择今日奖励" in title:
            target = None
            try:
                buttons = driver.find_elements(
                    By.CSS_SELECTOR, "button.daily-check-in__reward")
            except Exception:
                buttons = []
            for btn in buttons:
                try:
                    if not btn.is_displayed() or not btn.is_enabled():
                        continue
                    amount = ""
                    for amt in btn.find_elements(By.CSS_SELECTOR, ".daily-check-in__amount"):
                        amount = (amt.text or "").strip()
                        if amount:
                            break
                except Exception:
                    continue
                if "500" in amount or "积分" in amount:
                    target = btn
                    break

            if target is not None and reward_clicks < 6:
                try:
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", target)
                    time.sleep(0.2)
                    target.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", target)
                reward_clicks += 1
                logger_adapter.info(f"已点击“500 积分”奖励（第 {reward_clicks} 次），等待验证")
                time.sleep(2)
                continue

        time.sleep(1)

    title, status = get_checkin_state(driver, By)
    diag = collect_cap_diagnostics(driver)
    logger_adapter.warning(f"签到失败诊断: {json.dumps(diag, ensure_ascii=False)[:2000]}")
    detail = f"标题=[{title}] 状态=[{status}]"
    if last_problem:
        detail = f"{detail} 原因=[{last_problem}]"
    return False, f"签到未生效: {detail}"

def run_checkin(account_user=None, account_pwd=None):
    modules = import_selenium_modules()
    webdriver = modules['webdriver']
    ActionChains = modules['ActionChains']
    By = modules['By']
    EC = modules['EC']
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']
    
    current_user = account_user or user
    current_pwd = account_pwd or pwd
    driver = None
    retry_stats = {'count': 0}

    masked_user = f"{current_user[:3]}***{current_user[-3:] if len(current_user) > 6 else current_user}"
    
    class PrefixAdapter(logging.LoggerAdapter):
        def process(self, msg, kwargs):
            return '[%s] %s' % (self.extra['prefix'], msg), kwargs

    logger_adapter = PrefixAdapter(logger, {'prefix': masked_user})
    
    try:
        logger_adapter.info(f"开始执行签到任务...")
        
        logger_adapter.info("初始化 Selenium（账号专属配置）")
        driver = init_selenium(current_user)
        
        with open("stealth.min.js", mode="r") as f:
            js = f.read()
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": js})
        # 清理 ChromeDriver 注入的 cdc_ 变量，减少自动化特征
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": """
            (function () {
                try {
                    for (const k of Object.getOwnPropertyNames(window)) {
                        if (k.indexOf('cdc_') === 0 || k.indexOf('$cdc_') === 0) {
                            try { delete window[k]; } catch (e) {}
                        }
                    }
                } catch (e) {}
            })();
        """})
        try:
            real_ua = driver.execute_script("return navigator.userAgent;")
            logger_adapter.info(f"浏览器 User-Agent: {real_ua}")
        except Exception:
            pass
        
        wait = WebDriverWait(driver, timeout)
        
        load_cookies(driver, current_user)
        logger_adapter.info("正在跳转积分页...")
        driver.get("https://app.rainyun.com/account/reward/earn")
        time.sleep(3)
        
        if "/auth/login" in driver.current_url:
            logger_adapter.info("Cookie 已失效，使用账号密码登录")

            def fill_credentials():
                username_input = wait.until(EC.visibility_of_element_located((By.NAME, 'login-field')))
                password_input = wait.until(EC.visibility_of_element_located((By.NAME, 'login-password')))
                username_input.clear()
                username_input.send_keys(current_user)
                password_input.clear()
                password_input.send_keys(current_pwd)
                # 确保 Vue 的双向绑定收到输入事件
                driver.execute_script(
                    "for (const el of arguments) {"
                    "  el.dispatchEvent(new Event('input', {bubbles: true}));"
                    "  el.dispatchEvent(new Event('change', {bubbles: true}));"
                    "}", username_input, password_input)
                time.sleep(0.3)
                return password_input

            def click_login():
                login_button = wait.until(EC.element_to_be_clickable((By.XPATH,
                    '//*[@id="app"]/div[1]/div[1]/div/div[2]/fade/div/div/span/form/button')))
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", login_button)
                time.sleep(0.2)
                try:
                    login_button.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", login_button)

            def handle_captcha_if_any():
                """处理登录时可能出现的人机验证（Cap.js 或旧版腾讯验证码）"""
                deadline = time.time() + 10
                while time.time() < deadline:
                    try:
                        has_cap = driver.execute_script(
                            "return !!document.querySelector('cap-widget');")
                    except Exception:
                        has_cap = False
                    if has_cap:
                        logger_adapter.warning("触发人机验证（Cap）")
                        solved = solve_cap_captcha(driver, logger_adapter, timeout=45)
                        logger_adapter.info(f"人机验证结果: {solved}")
                        return

                    try:
                        iframes = driver.find_elements(
                            By.CSS_SELECTOR, "iframe[id^='tcaptcha_iframe']")
                    except Exception:
                        iframes = []
                    visible_iframe = None
                    for frame in iframes:
                        try:
                            if frame.is_displayed() and frame.size.get("width", 0) > 0:
                                visible_iframe = frame
                                break
                        except Exception:
                            continue
                    if visible_iframe is not None:
                        logger_adapter.warning("触发验证码（腾讯）")
                        driver.switch_to.frame(visible_iframe)
                        try:
                            process_captcha(driver, wait)
                        finally:
                            driver.switch_to.default_content()
                        return

                    if "/auth/login" not in driver.current_url:
                        # 已跳转，说明登录成功，无需验证
                        return
                    time.sleep(0.5)

                logger_adapter.info("未触发验证码")

            def wait_login_done(seconds):
                deadline = time.time() + seconds
                while time.time() < deadline:
                    if "/auth/login" not in driver.current_url:
                        return True
                    time.sleep(0.5)
                return "/auth/login" not in driver.current_url

            try:
                fill_credentials()
                click_login()
            except TimeoutException:
                logger_adapter.error("页面加载超时")
                return {
                    'status': False, 'msg': '页面加载超时', 'points': 0,
                    'username': masked_user,
                    'retries': retry_stats['count']
                }
            except Exception as e:
                logger_adapter.error(f"登录表单操作失败: {e}")
                return {
                    'status': False, 'msg': f'登录表单操作失败: {str(e)[:30]}', 'points': 0,
                    'username': masked_user,
                    'retries': retry_stats['count']
                }

            handle_captcha_if_any()
            logged_in = wait_login_done(15)

            if not logged_in:
                page_message = capture_page_message(driver)
                logger_adapter.warning(f"登录未跳转，页面提示: {page_message or '无'}")

                # 重试一次：重新填写并回车提交
                try:
                    password_input = fill_credentials()
                    from selenium.webdriver.common.keys import Keys
                    password_input.send_keys(Keys.ENTER)
                except Exception as e:
                    logger_adapter.warning(f"重试登录提交失败: {e}")
                handle_captcha_if_any()
                logged_in = wait_login_done(15)

            driver.switch_to.default_content()
            dismiss_modal_confirm(driver, timeout)

            if logged_in:
                logger_adapter.info("登录成功！")
                save_cookies(driver, current_user)
                driver.get("https://app.rainyun.com/account/reward/earn")
                time.sleep(2)
            else:
                page_message = capture_page_message(driver)
                logger_adapter.error(
                    f"登录失败，当前页面: {driver.current_url}"
                    + (f"，页面提示: {page_message}" if page_message else ""))
                return {
                    'status': False,
                    'msg': f'登录失败{(": " + page_message) if page_message else ""}',
                    'points': 0,
                    'username': masked_user,
                    'retries': retry_stats['count']
                }
        else:
            logger_adapter.info("Cookie 有效，免密登录成功！")
        
        if "/account/reward/earn" not in driver.current_url:
            driver.get("https://app.rainyun.com/account/reward/earn")

        driver.implicitly_wait(5)
        time.sleep(1)
        dismiss_modal_confirm(driver, timeout)
        dismiss_modal_confirm(driver, timeout)
        
        earn = find_reward_button(driver, By, timeout)
        btn_text = earn.text.strip() if earn is not None else ""
        logger_adapter.info(f"签到入口: [{btn_text}]")

        if earn is None:
            logger_adapter.error("未找到“每日签到”入口，签到页面可能未加载完成")
            return {
                'status': False, 'msg': '未找到每日签到入口', 'points': 0,
                'username': masked_user,
                'retries': retry_stats['count']
            }

        if "已完成" in btn_text or "已签到" in btn_text:
            logger_adapter.info("今日已签到，无需再次领取")
            checkin_ok, checkin_msg = True, "今日已签到"
        else:
            logger_adapter.info("点击“每日签到”打开签到弹窗")
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", earn)
                time.sleep(0.3)
                earn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", earn)

            checkin_ok, checkin_msg = claim_daily_reward(
                driver, By, logger_adapter, timeout=max(timeout, 90))
            logger_adapter.info(f"签到结果: 成功={checkin_ok}, 详情={checkin_msg}")

        current_points = read_points(driver, By)
        if current_points is not None:
            logger_adapter.info(f"当前剩余积分: {current_points} | 约为 {current_points / 2000:.2f} 元")
        else:
            logger_adapter.warning("未能读取页面积分")

        if not checkin_ok:
            logger_adapter.error(f"签到未成功: {checkin_msg}")
            return {
                'status': False,
                'msg': f'签到未成功: {checkin_msg}',
                'points': current_points if current_points is not None else 0,
                'username': masked_user,
                'retries': retry_stats['count']
            }

        logger_adapter.info(f"签到任务执行成功！({checkin_msg})")
        return {
            'status': True,
            'msg': f'签到成功（{checkin_msg}）',
            'points': current_points if current_points is not None else 0,
            'username': masked_user,
            'retries': retry_stats['count']
        }
            
    except Exception as e:
        logger_adapter.error(f"签到任务执行失败: {e}")
        import traceback
        logger_adapter.error(f"详细错误信息: {traceback.format_exc()}")
        return {
            'status': False,
            'msg': f'执行异常: {str(e)[:50]}...',
            'points': 0,
            'username': masked_user,
            'retries': retry_stats['count']
        }
    finally:
        if driver is not None:
            try:
                logger_adapter.info("正在关闭 WebDriver...")
                try:
                    driver.quit()
                    logger_adapter.info("WebDriver 已安全关闭")
                except Exception as e:
                    logger_adapter.error(f"关闭 WebDriver 时出错: {e}")
                
                time.sleep(1)
                
                try:
                    if hasattr(driver, 'service') and driver.service.process:
                        process = driver.service.process
                        pid = process.pid
                        
                        if os.name == 'posix' and pid:
                            try:
                                subprocess.run(['pkill', '-9', '-P', str(pid)], stderr=subprocess.DEVNULL)
                            except Exception:
                                pass

                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.wait(timeout=2)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait()
                            logger_adapter.info(f"已终止 ChromeDriver 进程 (PID: {pid})")
                except Exception as e:
                    logger_adapter.debug(f"清理 ChromeDriver 进程时出错: {e}")
                        
            except Exception as e:
                logger_adapter.error(f"WebDriver 清理过程出现异常: {e}")
        
        try:
            unload_selenium_modules()
        except:
            pass

def parse_accounts():
    usernames_raw = os.getenv("RAINYUN_USER", "").replace("\r\n", "\n").replace("\r", "\n")
    passwords_raw = os.getenv("RAINYUN_PASS", "").replace("\r\n", "\n").replace("\r", "\n")
    
    usernames = [u for u in usernames_raw.split("\n") if u.strip()]
    passwords = [p for p in passwords_raw.split("\n") if p.strip()]
    
    if len(usernames) != len(passwords):
        logger.warning("用户名和密码数量不匹配，只使用匹配的部分")
        min_len = min(len(usernames), len(passwords))
        usernames = usernames[:min_len]
        passwords = passwords[:min_len]
    
    accounts = [(u.strip(), p.strip()) for u, p in zip(usernames, passwords) if u.strip() and p.strip()]
    
    if not accounts:
        single_user = os.getenv("RAINYUN_USER", "username")
        single_pwd = os.getenv("RAINYUN_PASS", "password")
        accounts = [(single_user, single_pwd)]
    
    logger.info(f"检测到 {len(accounts)} 个账号")
    for i, (username, _) in enumerate(accounts, 1):
        masked_user = f"{username[:3]}***{username[-3:] if len(username) > 6 else username}"
        logger.info(f"账号 {i}: {masked_user}")
    
    return accounts

def run_all_accounts():
    import concurrent.futures

    max_retries = int(os.getenv("CHECKIN_MAX_RETRIES", "2"))
    max_workers = int(os.getenv("MAX_WORKERS", "3"))
    stagger_delay = int(os.getenv("MAX_DELAY", "15"))
    
    accounts = parse_accounts()
    results = {}
    
    for i, (username, password) in enumerate(accounts):
        results[username] = {
            'password': password,
            'result': None,
            'retry_count': 0,
            'index': i + 1
        }
    
    pending_accounts = list(accounts)
    current_attempt = 0
    
    while pending_accounts and current_attempt <= max_retries:
        if current_attempt == 0:
            logger.info(f"========== 开始执行签到任务（共 {len(pending_accounts)} 个账号，并发数: {max_workers}） ==========")
        else:
            logger.info(f"========== 第 {current_attempt} 次重试（共 {len(pending_accounts)} 个失败账号） ==========")
        
        failed_accounts = []
        future_to_account = {}
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            for i, (username, password) in enumerate(pending_accounts):
                if i > 0 and stagger_delay > 0:
                     lower_bound = 5
                     upper_bound = max(5, stagger_delay)
                     actual_delay = random.randint(lower_bound, upper_bound)
                     logger.info(f"随机等待 {actual_delay} 秒后启动下一个账号任务...")
                     time.sleep(actual_delay)
                
                account_idx = results[username]['index']
                retry_info = f"（第 {results[username]['retry_count'] + 1} 次尝试）" if results[username]['retry_count'] > 0 else ""
                logger.info(f"========== 启动账号 {account_idx}/{len(accounts)} {retry_info} ==========")
                
                future = executor.submit(run_checkin, username, password)
                future_to_account[future] = username

            for future in concurrent.futures.as_completed(future_to_account):
                username = future_to_account[future]
                account_idx = results[username]['index']
                
                try:
                    result = future.result()
                    results[username]['result'] = result
                    
                    if result['status']:
                        logger.info(f"✅ 账号 {account_idx} 签到成功")
                    else:
                        logger.error(f"❌ 账号 {account_idx} 签到失败: {result['msg']}")
                        results[username]['retry_count'] += 1
                        if results[username]['retry_count'] <= max_retries:
                            failed_accounts.append((username, results[username]['password']))
                except Exception as e:
                    logger.error(f"❌ 账号 {account_idx} 执行异常: {e}")
                    results[username]['retry_count'] += 1
                    if results[username]['retry_count'] <= max_retries:
                        failed_accounts.append((username, results[username]['password']))

        pending_accounts = failed_accounts
        current_attempt += 1
        
        if pending_accounts:
            retry_wait = 60
            logger.info(f"等待 {retry_wait} 秒后开始重试 {len(pending_accounts)} 个失败账号...")
            time.sleep(retry_wait)
    
    final_results = [results[username]['result'] for username, _ in accounts]
    success_count = len([r for r in final_results if r and r['status']])
    
    retry_accounts = [(username, results[username]['retry_count']) for username, _ in accounts if results[username]['retry_count'] > 0]
    if retry_accounts:
        logger.info(f"重试统计: {len(retry_accounts)} 个账号进行了重试")
        for username, count in retry_accounts:
            masked_user = f"{username[:3]}***{username[-3:] if len(username) > 6 else username}"
            final_status = "成功" if results[username]['result'] and results[username]['result']['status'] else "失败"
            logger.info(f"  - {masked_user}: 重试 {count} 次, 最终{final_status}")
    
    failed_count = len(accounts) - success_count
    notify_only_failure = os.getenv("NOTIFY_ONLY_FAILURE", "false").lower() == "true"
    
    if accounts:
        if notify_only_failure and failed_count == 0:
            logger.info("所有账号签到成功，跳过推送通知（NOTIFY_ONLY_FAILURE=true）")
        else:
            try:
                import notify
                logger.info("正在发送通知...")
                
                notification_title = f"雨云签到: {success_count}/{len(accounts)} 成功"
                notification_content = f"雨云自动签到结果汇总：\n\n总账户数: {len(accounts)}\n成功账户数: {success_count}\n失败账户数: {failed_count}\n\n详细结果：\n"
                
                for i, result in enumerate(final_results, 1):
                    if result:
                        if result['status']:
                            notification_content += f"\n{i}. {result['username']}: ✅ 成功 - 积分 {result['points']}"
                        else:
                            notification_content += f"\n{i}. {result['username']}: ❌ 失败 - {result['msg']}"
                
                notify.send(notification_title, notification_content)
            except Exception as e:
                logger.warning(f"发送通知失败: {e}")
    
    logger.info("任务完成，执行最终清理...")
    cleanup_zombie_processes()
    
    return success_count > 0


if __name__ == "__main__":
    timeout = int(os.getenv("TIMEOUT", "15000")) // 1000
    max_delay = int(os.getenv("MAX_DELAY", "5"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    linux = os.getenv("LINUX_MODE", "true").lower() == "true" or os.path.exists("/.dockerenv")
    
    user = os.getenv("RAINYUN_USER", "username").split("|")[0]
    pwd = os.getenv("RAINYUN_PASS", "password").split("|")[0]
    
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

    ver = "2.6 (ICR + Cookie)"
    logger.info("------------------------------------------------------------------")
    logger.info(f"雨云自动签到工作流 v{ver}")
    logger.info("------------------------------------------------------------------")
    
    setup_sigchld_handler()
    cleanup_zombie_processes()
    
    run_all_accounts()

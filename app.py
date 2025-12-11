from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import requests
import os
import json
import time
import sys
from threading import Thread, Event
from datetime import datetime, timedelta
from urllib.parse import quote

class TwitterDownloader:
    def __init__(self, headless=False):
        chrome_options = Options()
        if headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        print("Starting browser...")
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, 20)
        self.base_folder = "twitter_downloads"
        os.makedirs(self.base_folder, exist_ok=True)
    
    def save_cookies(self, filename="twitter_cookies.json"):
        try:
            cookies = self.driver.get_cookies()
            with open(filename, 'w') as f:
                json.dump(cookies, f, indent=2)
            print(f"✅ Cookies saved: {filename}")
            return True
        except Exception as e:
            print(f"❌ Error saving cookies: {str(e)}")
            return False
    
    def load_cookies(self, filename="twitter_cookies.json"):
        try:
            if not os.path.exists(filename):
                print(f"⚠️  Cookie file not found: {filename}")
                return False
            
            self.driver.get("https://x.com")
            time.sleep(2)
            
            with open(filename, 'r') as f:
                cookies = json.load(f)
            
            for cookie in cookies:
                if 'sameSite' in cookie and cookie['sameSite'] not in ['Strict', 'Lax', 'None']:
                    cookie['sameSite'] = 'None'
                if 'expiry' in cookie:
                    cookie['expiry'] = int(cookie['expiry'])
                try:
                    self.driver.add_cookie(cookie)
                except:
                    pass
            
            self.driver.refresh()
            time.sleep(5)  # Wait longer for page to fully load
            
            # Check multiple indicators of successful login
            current_url = self.driver.current_url.lower()
            
            # Check if still on login page (failed login)
            if "login" in current_url or "i/flow/login" in current_url:
                print("❌ Cookies expired or invalid - still on login page")
                return False
            
            # Check if redirected to home/timeline
            if "home" in current_url or current_url == "https://x.com/":
                # Double check by looking for timeline elements
                try:
                    # Wait and check if timeline/feed elements exist
                    time.sleep(2)
                    # Look for common logged-in elements
                    page_source = self.driver.page_source.lower()
                    
                    # Check for indicators of being logged in
                    logged_in_indicators = [
                        'aria-label="home timeline"',
                        'aria-label="timeline:',
                        'data-testid="primarycolumn"',
                        'data-testid="tweetbutton"'
                    ]
                    
                    has_indicator = any(indicator in page_source for indicator in logged_in_indicators)
                    
                    if has_indicator:
                        print("✅ Login successful!")
                        return True
                    else:
                        print("⚠️  Cookies may be expired - login elements not found")
                        return False
                except:
                    # If we can't verify, but we're not on login page, assume success
                    print("✅ Login successful!")
                    return True
            else:
                print("⚠️  Cookies may be expired - unexpected page")
                return False
                
        except Exception as e:
            print(f"❌ Error loading cookies: {str(e)}")
            return False
    
    def manual_login(self):
        """
        This method is no longer used. User should manually get cookies instead.
        """
        return False
    
    def save_progress(self, user_folder, downloaded_urls, media_data, current_date=None, start_year=None, end_year=None, username=None):
        try:
            progress_file = os.path.join(user_folder, "progress_v2.json")
            progress_data = {
                'downloaded_urls': list(downloaded_urls),
                'media_data': media_data,
                'timestamp': time.time()
            }
            # Save search parameters for resume
            if current_date:
                progress_data['current_date'] = current_date.strftime("%Y-%m-%d")
            if start_year:
                progress_data['start_year'] = start_year
            if end_year:
                progress_data['end_year'] = end_year
            if username:
                progress_data['username'] = username
            
            with open(progress_file, 'w') as f:
                json.dump(progress_data, f, indent=2)
            return True
        except Exception as e:
            print(f"⚠️  Could not save progress: {str(e)}")
            return False
    
    def load_progress(self, user_folder):
        try:
            progress_file = os.path.join(user_folder, "progress_v2.json")
            if os.path.exists(progress_file):
                with open(progress_file, 'r') as f:
                    progress_data = json.load(f)
                
                downloaded_urls = set(progress_data['downloaded_urls'])
                media_data = progress_data['media_data']
                
                # Load search parameters if available
                current_date = None
                if 'current_date' in progress_data:
                    current_date = datetime.strptime(progress_data['current_date'], "%Y-%m-%d")
                
                return downloaded_urls, media_data, progress_data.get('username'), progress_data.get('start_year'), progress_data.get('end_year'), current_date
        except:
            pass
        return set(), [], None, None, None, None
    
    def download_media(self, url, folder, filename, max_retries=3):
        # Create folder if not exists
        os.makedirs(folder, exist_ok=True)
        filepath = os.path.join(folder, filename)
        
        for attempt in range(max_retries):
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://x.com/'
                }
                
                response = requests.get(url, stream=True, headers=headers, timeout=15)
                response.raise_for_status()
                
                content_length = response.headers.get('content-length')
                if content_length and int(content_length) < 5000:
                    return False
                
                with open(filepath, 'wb') as file:
                    for chunk in response.iter_content(chunk_size=8192):
                        file.write(chunk)
                
                file_size = os.path.getsize(filepath)
                if file_size < 5000:
                    os.remove(filepath)
                    return False
                
                size_str = f"{file_size/(1024*1024):.1f}MB" if file_size > 1024*1024 else f"{file_size/1024:.0f}KB"
                print(f"✓ Downloaded: {filename} ({size_str})")
                return True
                
            except requests.Timeout:
                print(f"⏱️  Timeout (attempt {attempt+1}/{max_retries}): {filename}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(1)
                    continue
            finally:
                if os.path.exists(filepath) and os.path.getsize(filepath) < 5000:
                    try:
                        os.remove(filepath)
                    except:
                        pass
        
        print(f"❌ Failed after {max_retries} attempts: {filename}")
        return False
    
    def format_duration(self, seconds):
        """Format seconds into readable duration string"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"
    
    def check_no_results(self):
        try:
            # Check for "No results" message
            no_results_texts = [
                "No results for",
                "Try searching for something else"
            ]
            
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            for text in no_results_texts:
                if text in page_text:
                    return True
            return False
        except:
            return False
    
    def download_user_media_by_date(self, username, start_year, end_year=None, resume_date=None):
        start_time = time.time()  # Track execution time
        last_activity = time.time()
        
        def heartbeat_monitor():
            while not stop_event.is_set():
                time.sleep(30)
                if not stop_event.is_set():
                    elapsed = int(time.time() - last_activity)
                    print(f"💓 Heartbeat: Still running... (last activity: {elapsed}s ago)")
        
        stop_event = Event()
        monitor_thread = Thread(target=heartbeat_monitor, daemon=True)
        monitor_thread.start()
        
        try:
            user_folder = os.path.join(self.base_folder, f"@{username}")
            images_folder = os.path.join(user_folder, "images")
            os.makedirs(images_folder, exist_ok=True)  # Base images folder
            
            downloaded_urls, media_data, _, _, _, _ = self.load_progress(user_folder)
            if downloaded_urls:
                print(f"📥 Loaded progress: {len(downloaded_urls)} images already downloaded")
            
            total_images = len(downloaded_urls)
            
            # Set end year to current year if not specified
            if end_year is None:
                end_year = datetime.now().year
            
            print(f"\n⏬ Starting date-based search download...")
            print(f"📅 Date range: {start_year} - {end_year}\n")
            
            # Resume from saved date or start from beginning
            if resume_date:
                current_date = resume_date
                print(f"🔄 Resuming from: {current_date.strftime('%B %Y')}\n")
            else:
                current_date = datetime(start_year, 1, 1)
                print(f"🆕 Starting fresh from: {current_date.strftime('%B %Y')}\n")
            
            end_date_limit = datetime(end_year, 12, 31)
            
            while current_date <= end_date_limit:
                # Calculate month range
                start_date = current_date
                # Get last day of current month
                if current_date.month == 12:
                    end_date = datetime(current_date.year + 1, 1, 1)
                else:
                    end_date = datetime(current_date.year, current_date.month + 1, 1)
                
                start_str = start_date.strftime("%Y-%m-%d")
                end_str = end_date.strftime("%Y-%m-%d")
                
                query = f"from:@{username} since:{start_str} until:{end_str}"
                encoded_query = quote(query)
                url = f"https://x.com/search?q={encoded_query}&src=typed_query&f=media"
                
                print(f"\n{'='*60}")
                print(f"📅 Month: {current_date.strftime('%B %Y')}")
                print(f"🔍 Query: {query}")
                print(f"{'='*60}")
                
                self.driver.get(url)
                time.sleep(5)
                last_activity = time.time()
                
                # Check for no results
                if self.check_no_results():
                    print(f"⚠️  No posts found for {current_date.strftime('%B %Y')}")
                    # Move to next month
                    if current_date.month == 12:
                        current_date = datetime(current_date.year + 1, 1, 1)
                    else:
                        current_date = datetime(current_date.year, current_date.month + 1, 1)
                    continue
                
                print(f"✅ Posts found! Starting download...")
                
                scroll_num = 0
                no_new_images_count = 0
                month_downloads = 0
                
                while True:
                    scroll_num += 1
                    print(f"\n📜 Scroll #{scroll_num} (Month total: {month_downloads})")
                    last_activity = time.time()
                    
                    # Find all rows in the grid
                    try:
                        # Look for the grid container rows
                        grid_rows = self.driver.find_elements(By.XPATH, '//div[contains(@class, "r-18u37iz") and contains(@class, "r-9aw3ui")]')
                        if not grid_rows:
                            # Fallback: try to find list items directly
                            grid_rows = [self.driver.find_element(By.TAG_NAME, 'body')]
                        last_activity = time.time()
                    except Exception as e:
                        print(f"⚠️  Error finding grid rows: {str(e)}")
                        time.sleep(2)
                        break
                    
                    # Give extra time for rows to fully render
                    time.sleep(2)
                    print(f"🔍 Found {len(grid_rows)} rows to process")
                    
                    skipped_duplicate = 0
                    skipped_profile = 0
                    skipped_other = 0
                    new_downloads = 0
                    
                    # Get all unique image base URLs from current view
                    processed_in_scroll = set()
                    
                    # Process each row
                    for row_idx, row in enumerate(grid_rows):
                        try:
                            # Find all posts (list items) in this row
                            posts = row.find_elements(By.XPATH, './/li[@role="listitem"]')
                            if not posts:
                                continue
                            
                            print(f"\n   📊 Row {row_idx + 1}: {len(posts)} posts")
                            
                            # Process each post in the row
                            for post_idx, post in enumerate(posts):
                                try:
                                    # Find image in this specific post
                                    post_images = post.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                    if not post_images:
                                        print(f"      ⚪ Post {post_idx + 1}/{len(posts)}: No media images found")
                                        continue
                                    
                                    print(f"      🔸 Post {post_idx + 1}/{len(posts)}")
                                    last_activity = time.time()
                                    
                                    # Check if this post has multiple images (carousel) FIRST
                                    has_multiple = False
                                    
                                    # Look for the carousel SVG icon in this post
                                    try:
                                        # Find all SVGs in this post
                                        svgs = post.find_elements(By.TAG_NAME, 'svg')
                                        for svg in svgs:
                                            try:
                                                # Get all path elements
                                                paths = svg.find_elements(By.TAG_NAME, 'path')
                                                for path in paths:
                                                    d_attr = path.get_attribute('d')
                                                    # Check if this path contains the carousel icon signature
                                                    if d_attr and ('M2 8.5C2 7.12' in d_attr or 'M19.5 4c.28' in d_attr):
                                                        has_multiple = True
                                                        print(f"         🎠 Carousel detected!")
                                                        break
                                                if has_multiple:
                                                    break
                                            except:
                                                continue
                                    except:
                                        pass
                                    
                                    # If carousel detected, handle it separately
                                    if has_multiple:
                                        # Find the first image to click
                                        post_images = post.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                        if not post_images:
                                            continue
                                        
                                        first_img = post_images[0]
                                        img_url = first_img.get_attribute('src')
                                        
                                        if not img_url or 'pbs.twimg.com/media' not in img_url:
                                            continue
                                        
                                        base_url = img_url.split('?')[0]
                                        
                                        if 'profile' in base_url.lower() or 'emoji' in base_url.lower():
                                            skipped_profile += 1
                                            continue
                                        
                                        # For carousel, only skip if we've already processed this carousel
                                        # Check if this exact carousel post was already done (not just first image)
                                        # We'll use a marker by checking if first image is in processed_in_scroll
                                        # But DON'T skip if only in downloaded_urls (might be from previous session)
                                        if base_url in processed_in_scroll:
                                            skipped_duplicate += 1
                                            print(f"         ⏭️  Carousel already processed in this scroll")
                                            continue
                                        
                                        # Click image to open detail view
                                        try:
                                            try:
                                                # Try normal click first
                                                first_img.click()
                                            except:
                                                # If click is intercepted, use JavaScript click
                                                print(f"         ⚠️  Click intercepted, trying JS click...")
                                                self.driver.execute_script("arguments[0].click();", first_img)
                                            
                                            time.sleep(3)  # Wait for detail view to load
                                            
                                            # Wait for carousel navigation to appear and get image count
                                            carousel_urls = []
                                            max_attempts = 10  # Try to navigate through carousel max 10 times
                                            
                                            for attempt in range(max_attempts):
                                                try:
                                                    # Scroll to ensure images are loaded in detail view
                                                    try:
                                                        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
                                                        time.sleep(0.5)
                                                    except:
                                                        pass
                                                    
                                                    # Get current image in detail view - ONLY from the modal dialog
                                                    # Find the modal/dialog container first
                                                    detail_images = []
                                                    try:
                                                        # Strategy 1: Find images inside modal/dialog with role
                                                        modal = self.driver.find_element(By.XPATH, '//div[@role="dialog"]')
                                                        detail_images = modal.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                                    except:
                                                        # Strategy 2: Find images in layered content (z-index based)
                                                        try:
                                                            # Look for images in higher z-index layers
                                                            all_imgs = self.driver.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                                            # Filter by checking if image is in foreground (has high z-index parent)
                                                            for img in all_imgs:
                                                                try:
                                                                    # Check if image is inside a container with high z-index
                                                                    z_index = self.driver.execute_script(
                                                                        "let el = arguments[0]; while(el) { let z = window.getComputedStyle(el).zIndex; if(z !== 'auto' && parseInt(z) > 100) return true; el = el.parentElement; } return false;",
                                                                        img
                                                                    )
                                                                    if z_index:
                                                                        detail_images.append(img)
                                                                except:
                                                                    continue
                                                        except:
                                                            # Strategy 3: Fallback - take the largest visible image
                                                            detail_images = self.driver.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                                    
                                                    found_new = False
                                                    for detail_img in detail_images:
                                                        detail_url = detail_img.get_attribute('src')
                                                        if detail_url and 'pbs.twimg.com/media' in detail_url:
                                                            detail_base = detail_url.split('?')[0]
                                                            if 'profile' not in detail_base.lower() and 'emoji' not in detail_base.lower():
                                                                if detail_base not in downloaded_urls and detail_base not in carousel_urls:
                                                                    carousel_urls.append(detail_base)
                                                                    found_new = True
                                                                    print(f"            📸 Found image {len(carousel_urls)}: {detail_base.split('/')[-1][:20]}...")
                                                                    # Only take ONE image per attempt (the current one in carousel)
                                                                    break
                                                    
                                                    if not found_new and attempt > 0:
                                                        # No new images found, probably reached the end
                                                        print(f"            ⚠️ No new images in this view (attempt {attempt + 1})")
                                                    
                                                    # Try to find and click "Next" button for carousel navigation
                                                    try:
                                                        # Look for next button with various possible selectors
                                                        next_buttons = []
                                                        # Primary: Look for the specific SVG path for Next arrow
                                                        next_buttons.extend(self.driver.find_elements(By.XPATH, '//button//svg//path[contains(@d, "M12.957 4.54L20.414 12l-7.457")]'))
                                                        next_buttons.extend(self.driver.find_elements(By.XPATH, '//div[@role="button"]//svg//path[contains(@d, "M12.957 4.54L20.414 12l-7.457")]'))
                                                        # Fallback: aria-label methods
                                                        next_buttons.extend(self.driver.find_elements(By.XPATH, '//button[@aria-label="Next"]'))
                                                        next_buttons.extend(self.driver.find_elements(By.XPATH, '//button[contains(@aria-label, "Next")]'))
                                                        next_buttons.extend(self.driver.find_elements(By.XPATH, '//div[@role="button" and contains(@aria-label, "Next")]'))
                                                        
                                                        # Filter out disabled or hidden buttons and get parent button
                                                        clickable_buttons = []
                                                        for btn in next_buttons:
                                                            try:
                                                                # Get the actual button element (parent of SVG/path)
                                                                if btn.tag_name in ['path', 'svg']:
                                                                    button_elem = btn.find_element(By.XPATH, './ancestor::button | ./ancestor::div[@role="button"]')
                                                                else:
                                                                    button_elem = btn
                                                                
                                                                if button_elem.is_displayed() and button_elem.is_enabled():
                                                                    clickable_buttons.append(button_elem)
                                                            except:
                                                                continue
                                                        
                                                        if clickable_buttons:
                                                            print(f"            → Clicking Next button (attempt {attempt + 1})")
                                                            clickable_buttons[0].click()
                                                            time.sleep(2)  # Wait for next image to load
                                                        else:
                                                            # No next button found, we've seen all images
                                                            print(f"            ⚠️ No more Next button found (attempt {attempt + 1})")
                                                            break
                                                    except Exception as nav_error:
                                                        # No more navigation possible
                                                        print(f"            ⚠️ Navigation error: {str(nav_error)[:50]}")
                                                        break
                                                        
                                                except Exception as e:
                                                    break
                                            
                                            print(f"         🎠 Total carousel images found: {len(carousel_urls)}")
                                            
                                            # Mark first image as processed in this scroll to prevent re-processing
                                            if carousel_urls:
                                                processed_in_scroll.add(carousel_urls[0])
                                            
                                            # Download all images from carousel
                                            if carousel_urls:
                                                print(f"         🎠 Downloading {len(carousel_urls)} carousel images")
                                                for carousel_url in carousel_urls:
                                                    img_id = carousel_url.split('/')[-1]
                                                    
                                                    # Create year folder for this image
                                                    year_folder = os.path.join(images_folder, str(current_date.year))
                                                    
                                                    quality_urls = [
                                                        (carousel_url + '?format=jpg&name=orig', 'jpg'),
                                                        (carousel_url + '?format=png&name=orig', 'png'),
                                                        (carousel_url + '?format=jpg&name=4096x4096', 'jpg'),
                                                        (carousel_url + '?format=jpg&name=large', 'jpg'),
                                                    ]
                                                    
                                                    for img_url_quality, ext in quality_urls:
                                                        filename = f"{total_images + 1}_img_{img_id}.{ext}"
                                                        if self.download_media(img_url_quality, year_folder, filename):
                                                            downloaded_urls.add(carousel_url)
                                                            processed_in_scroll.add(carousel_url)
                                                            total_images += 1
                                                            new_downloads += 1
                                                            month_downloads += 1
                                                            media_data.append({
                                                                'type': 'image',
                                                                'filename': filename,
                                                                'year': current_date.year,
                                                                'folder': f"{current_date.year}/{filename}",
                                                                'url': img_url_quality,
                                                                'period': current_date.strftime("%Y-%m"),
                                                                'scroll': scroll_num
                                                            })
                                                            last_activity = time.time()
                                                            
                                                            if total_images % 50 == 0:
                                                                self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
                                                                print(f"💾 Progress saved: {total_images} images")
                                                            break
                                            
                                            # Close detail view by clicking the X button
                                            try:
                                                # Look for the close button with X icon (multiple strategies)
                                                close_buttons = []
                                                
                                                # Strategy 1: Find by SVG path (the X icon)
                                                close_buttons.extend(self.driver.find_elements(By.XPATH, '//svg//path[contains(@d, "M10.59 12L4.54 5.96")]'))
                                                
                                                # Strategy 2: Find by aria-label
                                                close_buttons.extend(self.driver.find_elements(By.XPATH, '//div[@role="button" and @aria-label="Close"]'))
                                                close_buttons.extend(self.driver.find_elements(By.XPATH, '//button[@aria-label="Close"]'))
                                                
                                                # Strategy 3: Find close button in top-left area (common pattern)
                                                close_buttons.extend(self.driver.find_elements(By.XPATH, '//div[contains(@class, "r-18u37iz")]//div[@role="button"]//svg'))
                                                
                                                # Strategy 4: Any clickable element with X path in it
                                                close_buttons.extend(self.driver.find_elements(By.XPATH, '//*[@role="button"]//svg[.//path[contains(@d, "10.59") or contains(@d, "M13.41")]]'))
                                                
                                                # Get parent button
                                                clickable_close = None
                                                for btn in close_buttons:
                                                    try:
                                                        # Navigate to parent button/div
                                                        if btn.tag_name in ['path', 'svg']:
                                                            # Try to find parent div[@role="button"] or button
                                                            try:
                                                                button_elem = btn.find_element(By.XPATH, './ancestor::div[@role="button"][1]')
                                                            except:
                                                                try:
                                                                    button_elem = btn.find_element(By.XPATH, './ancestor::button[1]')
                                                                except:
                                                                    button_elem = btn.find_element(By.XPATH, './ancestor::*[@role="button"][1]')
                                                        else:
                                                            button_elem = btn
                                                        
                                                        if button_elem.is_displayed() and button_elem.is_enabled():
                                                            clickable_close = button_elem
                                                            break
                                                    except:
                                                        continue
                                                
                                                if clickable_close:
                                                    clickable_close.click()
                                                    time.sleep(1.5)
                                                    print(f"         ✅ Closed carousel (clicked X button)")
                                                else:
                                                    # Fallback: Click outside the image area
                                                    print(f"         ⚠️  Close button not found, trying fallback...")
                                                    try:
                                                        # Click on a dark overlay area (usually closes modal)
                                                        self.driver.execute_script("document.body.click();")
                                                        time.sleep(1)
                                                    except:
                                                        pass
                                            except Exception as e:
                                                print(f"         ⚠️  Error closing: {str(e)[:40]}")
                                            
                                        except Exception as e:
                                            # If carousel fails, close modal and continue
                                            print(f"         ⚠️  Carousel error: {str(e)[:40]}")
                                            try:
                                                # Try to close modal by clicking X button
                                                close_buttons = self.driver.find_elements(By.XPATH, '//svg//path[contains(@d, "M10.59 12L4.54 5.96l1.42-1.42L12 10.59l6.04-6.05")]')
                                                if close_buttons:
                                                    button_elem = close_buttons[0].find_element(By.XPATH, './ancestor::div[@role="button"]')
                                                    button_elem.click()
                                                    time.sleep(1)
                                            except:
                                                pass
                                        
                                        # Continue to next post (skip the image loop below)
                                        continue
                                    
                                    # Process single images (non-carousel posts)
                                    post_images = post.find_elements(By.CSS_SELECTOR, 'img[src*="pbs.twimg.com/media"]')
                                    if not post_images:
                                        continue
                                    
                                    # Process this post's images
                                    for img in post_images:
                                        try:
                                            img_url = img.get_attribute('src')
                                            last_activity = time.time()
                                            
                                            if not img_url or 'pbs.twimg.com/media' not in img_url:
                                                skipped_other += 1
                                                print(f"         ⏭️  Not a media image (profile/emoji/etc)")
                                                continue
                                            
                                            base_url = img_url.split('?')[0]
                                            
                                            # Skip if already downloaded or processed in this scroll
                                            if base_url in downloaded_urls:
                                                skipped_duplicate += 1
                                                print(f"         ⏭️  Already downloaded before")
                                                continue
                                            
                                            if base_url in processed_in_scroll:
                                                skipped_duplicate += 1
                                                print(f"         ⏭️  Already processed in this scroll")
                                                continue
                                            
                                            if 'profile' in base_url.lower() or 'emoji' in base_url.lower():
                                                skipped_profile += 1
                                                print(f"         ⏭️  Profile or emoji image")
                                                continue
                                            
                                            # Single image download
                                            img_id = base_url.split('/')[-1]
                                            
                                            # Create year folder for this image
                                            year_folder = os.path.join(images_folder, str(current_date.year))
                                            
                                            quality_urls = [
                                                (base_url + '?format=jpg&name=orig', 'jpg'),
                                                (base_url + '?format=png&name=orig', 'png'),
                                                (base_url + '?format=jpg&name=4096x4096', 'jpg'),
                                                (base_url + '?format=jpg&name=large', 'jpg'),
                                            ]
                                            
                                            for img_url_quality, ext in quality_urls:
                                                filename = f"{total_images + 1}_img_{img_id}.{ext}"
                                                if self.download_media(img_url_quality, year_folder, filename):
                                                    downloaded_urls.add(base_url)
                                                    processed_in_scroll.add(base_url)
                                                    total_images += 1
                                                    new_downloads += 1
                                                    month_downloads += 1
                                                    media_data.append({
                                                        'type': 'image',
                                                        'filename': filename,
                                                        'year': current_date.year,
                                                        'folder': f"{current_date.year}/{filename}",
                                                        'url': img_url_quality,
                                                        'period': current_date.strftime("%Y-%m"),
                                                        'scroll': scroll_num
                                                    })
                                                    last_activity = time.time()
                                                    
                                                    if total_images % 50 == 0:
                                                        self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
                                                        print(f"💾 Progress saved: {total_images} images")
                                                    break
                                        except Exception as e:
                                            print(f"         ⚠️  Error: {str(e)[:40]}")
                                            skipped_other += 1
                                            continue
                                    
                                except Exception as e:
                                    print(f"      ⚠️  Error processing post {post_idx + 1}: {str(e)[:80]}")
                                    # Print more details for debugging
                                    import traceback
                                    error_detail = traceback.format_exc().split('\n')[-3:-1]
                                    if error_detail:
                                        print(f"           Detail: {error_detail[0][:100]}")
                                    continue
                        except Exception as e:
                            print(f"   ⚠️  Error processing row {row_idx + 1}: {str(e)[:50]}")
                            continue
                    
                    print(f"   ✅ New: {new_downloads}")
                    print(f"   ⏭️  Duplicates: {skipped_duplicate}")
                    print(f"   🚫 Skipped: {skipped_profile + skipped_other}")
                    
                    if new_downloads == 0:
                        no_new_images_count += 1
                        print(f"   ⚠️  No new images ({no_new_images_count}/3), waiting...")
                        time.sleep(3)  # Extra wait when no new images, maybe content is still loading
                        if no_new_images_count >= 3:
                            print(f"\n⛔ End of month results")
                            break
                    else:
                        no_new_images_count = 0
                    
                    print(f"📊 Month: {month_downloads} | Total: {total_images} images")
                    
                    try:
                        last_height = self.driver.execute_script("return document.body.scrollHeight")
                        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                        time.sleep(5)  # Longer delay to ensure content loads
                        last_activity = time.time()
                        
                        new_height = self.driver.execute_script("return document.body.scrollHeight")
                        if new_height == last_height:
                            print(f"   ⚠️  End of page, waiting for more content...")
                            time.sleep(4)  # Extra wait in case content is still loading
                            if self.driver.execute_script("return document.body.scrollHeight") == new_height:
                                print(f"\n⛔ No more content for this month")
                                break
                    except Exception as e:
                        print(f"⚠️  Scroll error: {str(e)}")
                        break
                
                print(f"✅ Completed {current_date.strftime('%B %Y')}: {month_downloads} images")
                
                # Save progress before moving to next month
                self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
                
                # Move to next month
                if current_date.month == 12:
                    current_date = datetime(current_date.year + 1, 1, 1)
                else:
                    current_date = datetime(current_date.year, current_date.month + 1, 1)
                time.sleep(4)  # Longer delay before moving to next month
            
            self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
            with open(os.path.join(user_folder, "metadata_v2.json"), 'w') as f:
                json.dump(media_data, f, indent=2)
            
            # Calculate total execution time
            total_time = time.time() - start_time
            
            print(f"\n{'='*60}")
            print(f"✅ Complete!")
            print(f"🖼️  Total Images: {total_images}")
            print(f"⏱️  Execution Time: {self.format_duration(total_time)}")
            print(f"📁 Folder: {user_folder}")
            print(f"{'='*60}")
            
        except KeyboardInterrupt:
            total_time = time.time() - start_time
            print(f"\n\n⏸️  Interrupted by user!")
            print(f"⏱️  Run time: {self.format_duration(total_time)}")
            print(f"💾 Saving progress...")
            self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
            print(f"✅ Progress saved. Run again to resume.")
        except Exception as e:
            total_time = time.time() - start_time
            print(f"❌ Error: {str(e)}")
            print(f"⏱️  Run time before error: {self.format_duration(total_time)}")
            import traceback
            traceback.print_exc()
            self.save_progress(user_folder, downloaded_urls, media_data, current_date, start_year, end_year, username)
        finally:
            stop_event.set()
            print("\n🔒 Closing browser...")
            self.driver.quit()

def main():
    print("="*60)
    print("X.com (Twitter) Media Downloader V2 (Date-Based Search)")
    print("="*60)
    
    downloader = TwitterDownloader(headless=False)
    print("✅ Browser ready\n")
    
    print("🍪 Loading cookies...")
    if not downloader.load_cookies("twitter_cookies.json"):
        print("\n" + "="*60)
        print("❌ COOKIES INVALID OR EXPIRED")
        print("="*60)
        print("\n📝 HOW TO GET COOKIES:\n")
        print("🎥 Watch tutorial video in this folder:")
        print("   'Tutorial_Cookie.mp4' (or other tutorial video)\n")
        print("📋 Quick summary:")
        print("   1. Login to https://x.com in Chrome")
        print("   2. Export cookies using method shown in video")
        print("   3. Save as 'twitter_cookies.json'")
        print("   4. Place in same folder as this program")
        print("   5. Run program again\n")
        print("="*60)
        downloader.driver.quit()
        return
    
    # Try to load previous session
    target_username = None
    start_year = None
    end_year = None
    resume_date = None
    
    print("\n🔍 Checking for previous sessions...")
    # Try to find existing progress files
    available_sessions = []
    
    if os.path.exists(downloader.base_folder):
        user_folders = [f for f in os.listdir(downloader.base_folder) if f.startswith('@')]
        
        for folder in user_folders:
            progress_file = os.path.join(downloader.base_folder, folder, "progress_v2.json")
            if os.path.exists(progress_file):
                user_folder = os.path.join(downloader.base_folder, folder)
                _, _, saved_username, saved_start_year, saved_end_year, saved_date = downloader.load_progress(user_folder)
                
                if saved_username and saved_start_year and saved_end_year and saved_date:
                    # Check if progress is not completed yet
                    end_date_limit = datetime(saved_end_year, 12, 31)
                    if saved_date <= end_date_limit:
                        mtime = os.path.getmtime(progress_file)
                        available_sessions.append({
                            'folder': user_folder,
                            'username': saved_username,
                            'start_year': saved_start_year,
                            'end_year': saved_end_year,
                            'resume_date': saved_date,
                            'last_run': mtime
                        })
        
        if available_sessions:
            # Sort by last run time (most recent first)
            available_sessions.sort(key=lambda x: x['last_run'], reverse=True)
            
            print(f"\n✅ Found {len(available_sessions)} unfinished session(s)!")
            print(f"\n{'='*60}")
            print("AVAILABLE SESSIONS:")
            print("="*60)
            
            for idx, session in enumerate(available_sessions, 1):
                from_time = datetime.fromtimestamp(session['last_run']).strftime('%Y-%m-%d %H:%M:%S')
                print(f"\n{idx}. @{session['username']}")
                print(f"   📅 Date range: {session['start_year']} - {session['end_year']}")
                print(f"   📍 Last position: {session['resume_date'].strftime('%B %Y')}")
                print(f"   🕒 Last run: {from_time}")
            
            print(f"\n{'='*60}")
            print(f"0. Start new session")
            print("="*60)
            
            choice = input(f"\nEnter your choice (0-{len(available_sessions)}): ").strip()
            
            try:
                choice_num = int(choice)
                if choice_num == 0:
                    # Start new session
                    print("\n🆕 Starting new session...\n")
                    target_username = None
                elif 1 <= choice_num <= len(available_sessions):
                    # Resume selected session
                    selected = available_sessions[choice_num - 1]
                    target_username = selected['username']
                    start_year = selected['start_year']
                    end_year = selected['end_year']
                    resume_date = selected['resume_date']
                    print(f"\n🔄 Resuming @{target_username} from {resume_date.strftime('%B %Y')}...\n")
                else:
                    # Invalid choice, use most recent
                    print(f"\n⚠️  Invalid choice. Using most recent session...\n")
                    selected = available_sessions[0]
                    target_username = selected['username']
                    start_year = selected['start_year']
                    end_year = selected['end_year']
                    resume_date = selected['resume_date']
            except ValueError:
                # Invalid input, use most recent
                print(f"\n⚠️  Invalid input. Using most recent session...\n")
                selected = available_sessions[0]
                target_username = selected['username']
                start_year = selected['start_year']
                end_year = selected['end_year']
                resume_date = selected['resume_date']
    
    if not target_username:
        print("\n⚠️  No previous session found or starting new session\n")
        
        print("="*60)
        target_username = input("Username (without @): ").strip()
        if not target_username:
            print("❌ Username required!")
            downloader.driver.quit()
            return
        
        try:
            start_year = input("Start year (e.g., 2019): ").strip()
            start_year = int(start_year) if start_year else 2019
            if start_year < 2006 or start_year > datetime.now().year:
                print(f"⚠️  Invalid year. Using 2019")
                start_year = 2019
        except:
            start_year = 2019
        
        try:
            end_year = input(f"End year (e.g., {datetime.now().year}): ").strip()
            end_year = int(end_year) if end_year else datetime.now().year
            if end_year < start_year:
                print(f"⚠️  End year cannot be before start year. Using current year.")
                end_year = datetime.now().year
            if end_year > datetime.now().year:
                print(f"⚠️  End year cannot be in the future. Using current year.")
                end_year = datetime.now().year
        except:
            end_year = datetime.now().year
        
        resume_date = None  # Start from beginning for new session
    else:
        # Previous session found, check if the date range is completed
        if resume_date:
            # Check if we've reached the end of the previous range
            end_date_limit = datetime(end_year, 12, 31)
            if resume_date > end_date_limit:
                # Previous range completed, ask for new year range
                print(f"\n✅ Previous range ({start_year}-{end_year}) completed!")
                print(f"📝 Using same username: @{target_username}\n")
                
                try:
                    new_start = input(f"New start year (e.g., {end_year + 1}): ").strip()
                    start_year = int(new_start) if new_start else end_year + 1
                    if start_year < 2006 or start_year > datetime.now().year:
                        print(f"⚠️  Invalid year. Using {end_year + 1}")
                        start_year = end_year + 1
                except:
                    start_year = end_year + 1
                
                try:
                    new_end = input(f"New end year (e.g., {datetime.now().year}): ").strip()
                    end_year = int(new_end) if new_end else datetime.now().year
                    if end_year < start_year:
                        print(f"⚠️  End year cannot be before start year. Using current year.")
                        end_year = datetime.now().year
                    if end_year > datetime.now().year:
                        print(f"⚠️  End year cannot be in the future. Using current year.")
                        end_year = datetime.now().year
                except:
                    end_year = datetime.now().year
                
                resume_date = None  # Start from beginning of new range
    
    print(f"\n🚀 Starting date-based download for @{target_username}...")
    print(f"📅 From: {start_year}-01-01")
    print(f"📅 To: {end_year}-12-31")
    downloader.download_user_media_by_date(target_username, start_year, end_year, resume_date)
    print("\n✅ Done!")

if __name__ == "__main__":
    main()

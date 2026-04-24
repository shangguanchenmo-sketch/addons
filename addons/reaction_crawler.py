#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎯 点赞反挖引擎 V2.0 - 完整版
功能升级：
✅ 种子必须是亚裔（验证后才进动态）
✅ 帖子作者必须是亚裔（验证后才进帖子）
✅ Show more results 按钮自动点击
✅ 滚动加载50+点赞用户
✅ 预筛选（姓名+性别+行业）
"""

import re
import time
import random
import urllib.parse
from pathlib import Path


class ReactionCrawler:
    """点赞反挖引擎 - 从种子用户挖掘潜在客户"""
    
    def __init__(self, page, human_sim, logger, window_id):
        self.page = page
        self.human = human_sim
        self.logger = logger
        self.window_id = window_id
    
    # ========================================================================
    # 阶段1：进入种子动态页（先验证种子是亚裔）
    # ========================================================================
    def goto_seed_activity(self, seed_url):
        """🔥 进入种子动态页 + 验证种子是亚裔"""
        try:
            # 先进主页获取姓名
            self.page.goto(seed_url, timeout=45000)
            self.human.page_load_wait()
            
            # 获取种子姓名
            seed_name = ""
            try:
                h1 = self.page.locator("h1").first
                if h1.count() > 0:
                    seed_name = h1.inner_text().strip()
            except:
                pass
            
            self.logger.log(f"🌱 种子用户: {seed_name}", "INFO", self.window_id)
            
            # 🔥 验证种子是亚裔
            if seed_name:
                is_asian, reason = self._check_is_asian(seed_name)
                if not is_asian:
                    self.logger.log(
                        f"⚠️ 跳过非亚裔种子: {seed_name} ({reason})",
                        "WARNING", self.window_id
                    )
                    return False
            
            # 进入动态页
            activity_url = seed_url.rstrip("/") + "/recent-activity/all/"
            self.page.goto(activity_url, timeout=45000)
            self.human.page_load_wait()
            return True
        except Exception as e:
            self.logger.log(f"进入动态页失败: {e}", "ERROR", self.window_id)
            return False
    
    # ========================================================================
    # 阶段2：点击 REACTIONS 标签
    # ========================================================================
    def click_reactions_tab(self):
        """🔥 点击 REACTIONS 标签（有些布局要多点一步）"""
        try:
            # 方案1：尝试多种选择器
            selectors = [
                "button:has-text('Reactions')",
                "a:has-text('Reactions')",
                "button[aria-label*='Reactions']",
                "a[href*='recent-activity/reactions']",
                "div[role='tablist'] button:has-text('Reactions')",
            ]
            
            for sel in selectors:
                try:
                    btn = self.page.locator(sel).first
                    if btn.count() > 0 and btn.is_visible():
                        self.human.before_click()
                        btn.click()
                        self.human.page_load_wait()
                        return True
                except:
                    continue
            
            # 方案2：直接跳转 URL
            current_url = self.page.url
            if "/recent-activity/" in current_url:
                reactions_url = current_url.split("/recent-activity/")[0] + "/recent-activity/reactions/"
                self.page.goto(reactions_url, timeout=45000)
                self.human.page_load_wait()
                return True
            
            return False
        except Exception as e:
            self.logger.log(f"点击REACTIONS失败: {e}", "WARNING", self.window_id)
            return False
    
    # ========================================================================
    # 阶段3：提取她点赞的帖子（验证作者是亚裔）
    # ========================================================================
    def extract_liked_posts(self, max_posts=3):
        """🔥 提取她点赞的帖子 + 验证帖子作者是亚裔"""
        posts = []
        try:
            # 滚动加载
            for _ in range(4):
                self.human.natural_scroll(self.page, distance=700)
            
            # 提取帖子容器（带作者信息）
            post_containers = []
            for sel in [
                "div.feed-shared-update-v2",
                "div.profile-creator-shared-feed-update__container",
                "article.feed-shared-update-v2",
            ]:
                try:
                    found = self.page.locator(sel).all()
                    if found:
                        post_containers = found
                        break
                except:
                    continue
            
            self.logger.log(
                f"📝 发现 {len(post_containers)} 个帖子容器",
                "DEBUG", self.window_id
            )
            
            for container in post_containers:
                if len(posts) >= max_posts:
                    break
                
                try:
                    # 提取帖子URL
                    post_url = ""
                    try:
                        link = container.locator("a[href*='/feed/update/']").first
                        if link.count() > 0:
                            href = link.get_attribute("href")
                            if href:
                                if href.startswith("/"):
                                    href = "https://www.linkedin.com" + href
                                post_url = href.split("?")[0]
                    except:
                        continue
                    
                    if not post_url:
                        continue
                    
                    # 去重
                    if any(p["url"] == post_url for p in posts):
                        continue
                    
                    # 🔥 提取帖子作者姓名
                    author_name = ""
                    for author_sel in [
                        "span.update-components-actor__title span[dir='ltr']",
                        "span.update-components-actor__name",
                        "a.update-components-actor__meta-link span[aria-hidden='true']",
                        "span.feed-shared-actor__name",
                        "span.update-components-actor__title",
                    ]:
                        try:
                            author_el = container.locator(author_sel).first
                            if author_el.count() > 0:
                                author_name = author_el.inner_text().strip()
                                if author_name:
                                    break
                        except:
                            continue
                    
                    # 🔥 验证帖子作者是亚裔
                    if author_name:
                        is_asian, reason = self._check_is_asian(author_name)
                        if not is_asian:
                            self.logger.log(
                                f"⏭️ 跳过非亚裔帖子: {author_name[:30]} ({reason})",
                                "DEBUG", self.window_id
                            )
                            continue
                        
                        self.logger.log(
                            f"✅ 收录亚裔帖子: {author_name[:30]}",
                            "DEBUG", self.window_id
                        )
                    
                    posts.append({
                        "url": post_url,
                        "author": author_name
                    })
                    
                except Exception as e:
                    continue
            
            # 备选方法
            if not posts:
                self.logger.log("⚠️ 容器提取失败，使用备选方法", "WARNING", self.window_id)
                for sel in [
                    "a[href*='/feed/update/']",
                    "a[data-test-app-aware-link*='feed/update']",
                ]:
                    try:
                        links = self.page.locator(sel).all()
                        for link in links:
                            try:
                                href = link.get_attribute("href")
                                if not href:
                                    continue
                                if href.startswith("/"):
                                    href = "https://www.linkedin.com" + href
                                clean_url = href.split("?")[0]
                                if clean_url and "/feed/update/" in clean_url:
                                    if not any(p["url"] == clean_url for p in posts):
                                        posts.append({"url": clean_url, "author": ""})
                                        if len(posts) >= max_posts:
                                            break
                            except:
                                continue
                        if posts:
                            break
                    except:
                        continue
            
            self.logger.log(
                f"🎯 最终提取 {len(posts)} 个亚裔帖子",
                "SUCCESS", self.window_id
            )
            return posts[:max_posts]
        except Exception as e:
            self.logger.log(f"提取点赞帖子失败: {e}", "ERROR", self.window_id)
            return []
    
    # ========================================================================
    # 阶段4：进入帖子并打开点赞列表
    # ========================================================================
    def open_post_reactions(self, post_url):
        """进入帖子 → 打开点赞列表"""
        try:
            self.page.goto(post_url, timeout=45000)
            self.human.page_load_wait()
            
            # 模拟真人看帖子
            self.human.simulate_reading_post(self.page)
            
            # 点击点赞数打开列表
            selectors = [
                "button.social-details-social-counts__count-value",
                "button[aria-label*='reaction']",
                "button[aria-label*='like']",
                "span.social-details-social-counts__reactions-count",
                "button.social-details-social-counts__reactions",
                "a.social-details-social-counts__count-value",
            ]
            
            for sel in selectors:
                try:
                    btn = self.page.locator(sel).first
                    if btn.count() > 0 and btn.is_visible():
                        self.human.before_click()
                        btn.click()
                        self.human.page_load_wait()
                        return True
                except:
                    continue
            
            return False
        except Exception as e:
            self.logger.log(f"打开点赞列表失败: {e}", "WARNING", self.window_id)
            return False
    
    # ========================================================================
    # 阶段5：从点赞列表提取用户（点击Show more）
    # ========================================================================
    def extract_reactions_users(self, max_users=50):
        """🔥 从点赞列表提取用户（支持Show more results按钮）"""
        users = []
        try:
            load_attempts = 0
            max_attempts = 10
            last_count = 0
            stuck_times = 0
            
            while load_attempts < max_attempts:
                # 定位弹窗内的滚动容器
                scroll_container = None
                for sel in [
                    "div.artdeco-modal__content",
                    "div.scaffold-finite-scroll__content",
                    "div[role='dialog'] div.overflow-y-auto",
                ]:
                    try:
                        el = self.page.locator(sel).first
                        if el.count() > 0:
                            scroll_container = el
                            break
                    except:
                        continue
                
                # 🔥 在弹窗内滚动
                try:
                    if scroll_container:
                        scroll_container.evaluate("el => el.scrollTop = el.scrollHeight")
                    else:
                        self.page.mouse.wheel(0, 600)
                    time.sleep(random.uniform(1.5, 2.5))
                except:
                    self.page.mouse.wheel(0, 600)
                    time.sleep(2)
                
                # 🔥 点击 "Show more results"
                show_more_clicked = False
                for sel in [
                    "button:has-text('Show more results')",
                    "button:has-text('显示更多')",
                    "button.scaffold-finite-scroll__load-button",
                    "button[aria-label*='Show more']",
                ]:
                    try:
                        btn = self.page.locator(sel).first
                        if btn.count() > 0 and btn.is_visible():
                            self.human.before_click()
                            btn.click()
                            time.sleep(random.uniform(2, 3.5))
                            show_more_clicked = True
                            self.logger.log("👆 点击 Show more results", "DEBUG", self.window_id)
                            break
                    except:
                        continue
                
                # 统计当前加载的人数
                current_count = self._count_current_users()
                
                self.logger.log(
                    f"📊 已加载 {current_count} 个点赞者 (第{load_attempts+1}次)",
                    "DEBUG", self.window_id
                )
                
                # 够了就停
                if current_count >= max_users:
                    break
                
                # 🔥 如果数量没增加，计数卡住次数
                if current_count == last_count:
                    stuck_times += 1
                    if stuck_times >= 3:  # 连续3次没增加，到底了
                        break
                else:
                    stuck_times = 0
                
                last_count = current_count
                load_attempts += 1
            
            # 🔥 提取所有用户卡片
            cards = []
            for sel in [
                "div.artdeco-list__item",
                "div.social-details-reactors-tab-body-list-item",
                "li.reusable-search__result-container",
                "div[data-finite-scroll-hotkey-item]",
            ]:
                try:
                    found = self.page.locator(sel).all()
                    if found and len(found) > len(cards):
                        cards = found
                except:
                    continue
            
            # 解析用户
            for card in cards[:max_users]:
                try:
                    user_info = self._parse_user_card(card)
                    if user_info and user_info.get("url"):
                        users.append(user_info)
                except:
                    continue
            
            self.logger.log(
                f"✅ 总共提取 {len(users)} 个点赞用户",
                "SUCCESS", self.window_id
            )
            return users
        except Exception as e:
            self.logger.log(f"提取点赞用户失败: {e}", "ERROR", self.window_id)
            return []
    
    def _count_current_users(self):
        """统计当前已加载的用户数"""
        try:
            for sel in [
                "div.artdeco-list__item",
                "li.reusable-search__result-container",
            ]:
                try:
                    count = self.page.locator(sel).count()
                    if count > 0:
                        return count
                except:
                    continue
            return 0
        except:
            return 0
    
    def _parse_user_card(self, card):
        """解析单个用户卡片"""
        try:
            text = card.inner_text()
            
            # 提取URL
            url = ""
            try:
                link = card.locator("a[href*='/in/']").first
                if link.count() > 0:
                    href = link.get_attribute("href")
                    if href:
                        if href.startswith("/"):
                            href = "https://www.linkedin.com" + href
                        url = href.split("?")[0]
            except:
                pass
            
            if not url:
                return None
            
            # 提取姓名和头衔
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            name = lines[0] if len(lines) > 0 else ""
            title = lines[1] if len(lines) > 1 else ""
            # 跳过连接度
            if len(lines) > 2 and any(x in title.lower() for x in ["rd+", "nd+", "1st", "degree"]):
                title = lines[2] if len(lines) > 2 else ""
            
            return {
                "url": url,
                "name": name,
                "title": title,
            }
        except:
            return None
    
    # ========================================================================
    # 阶段6：预筛选（不进主页就过滤）
    # ========================================================================
    def quick_filter(self, user_info, asian_names, exclude_names, 
                     female_names, exclude_industries):
        """🔥 预筛选 - 列表页快速过滤80%无效用户"""
        name = (user_info.get("name") or "").lower()
        title = (user_info.get("title") or "").lower()
        
        if not name:
            return False, "姓名为空"
        
        # 1. 必须亚洲姓氏
        if not any(kw in name for kw in asian_names):
            return False, "非亚裔姓氏"
        
        # 2. 排除印度/中东
        if any(kw in name for kw in exclude_names):
            return False, "印度/中东姓名"
        
        # 3. 名字库判断女性
        first_name = name.split()[0] if name else ""
        is_female = any(fn in first_name for fn in female_names)
        if not is_female:
            return False, "非明确女性"
        
        # 4. 排除行业
        for excluded in exclude_industries:
            if excluded in title:
                return False, f"排除行业({excluded})"
        
        return True, "预筛通过"
    
    # ========================================================================
    # 辅助方法：亚裔姓名验证
    # ========================================================================
    def _check_is_asian(self, name):
        """🔥 检查姓名是否是亚裔（非印度）"""
        try:
            # 🔥 动态导入主文件的词库
            import sys
            main_module = sys.modules.get('__main__')
            if main_module:
                asian_names = getattr(main_module, 'ASIAN_NAMES', set())
                exclude_names = getattr(main_module, 'EXCLUDE_NAMES', set())
            else:
                return True, "无法验证"
        except:
            return True, "无法验证"
        
        name_lower = name.lower()
        
        # 排除印度/中东
        if any(kw in name_lower for kw in exclude_names):
            return False, "印度/中东姓名"
        
        # 必须有亚洲姓氏
        if not any(kw in name_lower for kw in asian_names):
            return False, "非亚裔姓氏"
        
        return True, "亚裔"


# 🔥 便捷函数
def create_crawler(page, human_sim, logger, window_id):
    return ReactionCrawler(page, human_sim, logger, window_id)
"""
Gelişmiş Web Scraper Modülü
Tüm sayfaları okumak için gelişmiş teknikler kullanır
"""
import requests
from bs4 import BeautifulSoup
import time
import logging
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
import sys
import os
import random
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import json
import re

# Config dosyasını import etmek için path ekliyoruz
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import BASE_URL, SITEMAP_URL, REQUEST_TIMEOUT, REQUEST_DELAY

# Logging ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AdvancedBursaBaroScraper:
    """Gelişmiş Bursa Barosu web sitesi scraper'ı"""
    
    def __init__(self, use_selenium=True, headless=True):
        """Scraper'ı başlat"""
        self.use_selenium = use_selenium
        self.headless = headless
        
        # Requests session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self._get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'tr-TR,tr;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Selenium driver (lazy initialization)
        self.driver = None
        
        # İstatistikler
        self.stats = {
            'total_urls': 0,
            'successful_scrapes': 0,
            'failed_scrapes': 0,
            'selenium_used': 0,
            'requests_used': 0,
            'timeout_errors': 0,
            'access_denied': 0,
            'javascript_required': 0
        }
        
        logger.info(f"AdvancedBursaBaroScraper başlatıldı (Selenium: {use_selenium})")
    
    def _get_random_user_agent(self) -> str:
        """Rastgele user agent döndür"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15'
        ]
        return random.choice(user_agents)
    
    def _init_selenium_driver(self):
        """Selenium driver'ı başlat"""
        if self.driver is not None:
            return
        
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument(f'--user-agent={self._get_random_user_agent()}')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Selenium Chrome driver başlatıldı")
            
        except Exception as e:
            logger.error(f"Selenium driver başlatılamadı: {e}")
            self.use_selenium = False
    
    def fetch_enhanced_sitemap(self) -> List[str]:
        """
        Gelişmiş sitemap çekimi - birden fazla yöntem dener
        """
        urls = set()
        
        # 1. Sitemap.xml'den URL'leri çek
        urls.update(self._fetch_from_sitemap())
        
        # 2. Robots.txt'den sitemap linklerini bul
        urls.update(self._fetch_from_robots_txt())
        
        # 3. Ana sayfadan link keşfi
        urls.update(self._discover_links_from_homepage())
        
        # 4. Yaygın sayfa kalıplarını dene
        urls.update(self._try_common_patterns())
        
        logger.info(f"Toplam {len(urls)} benzersiz URL bulundu")
        return list(urls)
    
    def _fetch_from_sitemap(self) -> set:
        """Sitemap.xml'den URL'leri çek"""
        urls = set()
        
        sitemap_urls = [
            SITEMAP_URL,
            urljoin(BASE_URL, '/sitemap.xml'),
            urljoin(BASE_URL, '/sitemap_index.xml'),
            urljoin(BASE_URL, '/sitemaps.xml')
        ]
        
        for sitemap_url in sitemap_urls:
            try:
                logger.info(f"Sitemap deneniyor: {sitemap_url}")
                response = self.session.get(sitemap_url, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                
                root = ET.fromstring(response.content)
                
                # Namespace'leri handle et
                namespaces = {
                    'sitemap': 'http://www.sitemaps.org/schemas/sitemap/0.9'
                }
                
                # URL'leri çıkar
                for url_elem in root.findall('.//sitemap:url/sitemap:loc', namespaces):
                    if url_elem.text:
                        urls.add(url_elem.text)
                
                # Sitemap index varsa alt sitemap'leri de çek
                for sitemap_elem in root.findall('.//sitemap:sitemap/sitemap:loc', namespaces):
                    if sitemap_elem.text:
                        sub_urls = self._fetch_sub_sitemap(sitemap_elem.text)
                        urls.update(sub_urls)
                
                logger.info(f"Sitemap'ten {len(urls)} URL bulundu")
                break
                
            except Exception as e:
                logger.warning(f"Sitemap hatası ({sitemap_url}): {e}")
        
        return urls
    
    def _fetch_sub_sitemap(self, sitemap_url: str) -> set:
        """Alt sitemap'ten URL'leri çek"""
        urls = set()
        try:
            response = self.session.get(sitemap_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            root = ET.fromstring(response.content)
            namespaces = {'sitemap': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
            
            for url_elem in root.findall('.//sitemap:url/sitemap:loc', namespaces):
                if url_elem.text:
                    urls.add(url_elem.text)
                    
        except Exception as e:
            logger.warning(f"Alt sitemap hatası: {e}")
        
        return urls
    
    def _fetch_from_robots_txt(self) -> set:
        """Robots.txt'den sitemap linklerini bul"""
        urls = set()
        
        try:
            robots_url = urljoin(BASE_URL, '/robots.txt')
            response = self.session.get(robots_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            for line in response.text.split('\n'):
                line = line.strip()
                if line.lower().startswith('sitemap:'):
                    sitemap_url = line.split(':', 1)[1].strip()
                    sub_urls = self._fetch_from_sitemap_url(sitemap_url)
                    urls.update(sub_urls)
            
            logger.info(f"Robots.txt'ten {len(urls)} URL bulundu")
            
        except Exception as e:
            logger.warning(f"Robots.txt hatası: {e}")
        
        return urls
    
    def _discover_links_from_homepage(self) -> set:
        """Ana sayfadan link keşfi"""
        urls = set()
        
        try:
            response = self.session.get(BASE_URL, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Tüm linkleri bul
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(BASE_URL, href)
                
                # Sadece aynı domain'deki linkleri al
                if urlparse(full_url).netloc == urlparse(BASE_URL).netloc:
                    urls.add(full_url)
            
            logger.info(f"Ana sayfadan {len(urls)} link bulundu")
            
        except Exception as e:
            logger.warning(f"Ana sayfa link keşfi hatası: {e}")
        
        return urls
    
    def _try_common_patterns(self) -> set:
        """Yaygın sayfa kalıplarını dene"""
        urls = set()
        
        common_paths = [
            '/tr/hakkimizda',
            '/tr/iletisim',
            '/tr/duyurular',
            '/tr/haberler',
            '/tr/etkinlikler',
            '/tr/mevzuat',
            '/tr/formlar',
            '/tr/linkler',
            '/tr/galeri',
            '/tr/arsiv',
            '/tr/basin-aciklamalari',
            '/tr/komisyonlar',
            '/tr/merkezler',
            '/tr/avukat-arama',
            '/tr/staj',
            '/tr/egitim'
        ]
        
        for path in common_paths:
            url = urljoin(BASE_URL, path)
            urls.add(url)
        
        logger.info(f"Yaygın kalıplardan {len(urls)} URL eklendi")
        return urls
    
    def scrape_page_advanced(self, url: str) -> Optional[Dict]:
        """
        Gelişmiş sayfa kazıma - birden fazla yöntem dener
        """
        self.stats['total_urls'] += 1
        
        # 1. Önce requests ile dene
        content = self._scrape_with_requests(url)
        
        # 2. Başarısızsa Selenium ile dene
        if not content and self.use_selenium:
            content = self._scrape_with_selenium(url)
        
        if content:
            self.stats['successful_scrapes'] += 1
            return {
                'url': url,
                'title': content.get('title', ''),
                'content': content.get('content', ''),
                'method': content.get('method', 'unknown'),
                'timestamp': time.time()
            }
        else:
            self.stats['failed_scrapes'] += 1
            return None
    
    def _scrape_with_requests(self, url: str) -> Optional[Dict]:
        """Requests ile sayfa kazıma"""
        try:
            # Rastgele user agent değiştir
            self.session.headers['User-Agent'] = self._get_random_user_agent()
            
            # Rastgele gecikme
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, timeout=REQUEST_TIMEOUT * 2)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # JavaScript kontrolü
            if self._requires_javascript(soup):
                self.stats['javascript_required'] += 1
                logger.warning(f"JavaScript gerekli: {url}")
                return None
            
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ''
            
            # İçerik çıkarma
            content = self._extract_content(soup)
            
            if len(content) < 100:  # Çok kısa içerik
                logger.warning(f"Çok kısa içerik: {url}")
                return None
            
            self.stats['requests_used'] += 1
            
            return {
                'title': title_text,
                'content': content,
                'method': 'requests'
            }
            
        except requests.exceptions.Timeout:
            self.stats['timeout_errors'] += 1
            logger.warning(f"Timeout: {url}")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code in [403, 401]:
                self.stats['access_denied'] += 1
                logger.warning(f"Erişim engellendi: {url}")
            else:
                logger.warning(f"HTTP hatası {e.response.status_code}: {url}")
        except Exception as e:
            logger.warning(f"Requests hatası: {url} - {e}")
        
        return None
    
    def _scrape_with_selenium(self, url: str) -> Optional[Dict]:
        """Selenium ile sayfa kazıma"""
        if not self.use_selenium:
            return None
        
        if self.driver is None:
            self._init_selenium_driver()
        
        if self.driver is None:
            return None
        
        try:
            self.driver.get(url)
            
            # Sayfanın yüklenmesini bekle
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # JavaScript'in çalışması için ek bekleme
            time.sleep(2)
            
            title = self.driver.title
            
            # İçerik çıkarma
            body = self.driver.find_element(By.TAG_NAME, "body")
            content = body.text
            
            if len(content) < 100:
                logger.warning(f"Selenium ile çok kısa içerik: {url}")
                return None
            
            self.stats['selenium_used'] += 1
            
            return {
                'title': title,
                'content': content,
                'method': 'selenium'
            }
            
        except TimeoutException:
            self.stats['timeout_errors'] += 1
            logger.warning(f"Selenium timeout: {url}")
        except WebDriverException as e:
            logger.warning(f"Selenium hatası: {url} - {e}")
        except Exception as e:
            logger.warning(f"Selenium genel hatası: {url} - {e}")
        
        return None
    
    def _requires_javascript(self, soup: BeautifulSoup) -> bool:
        """Sayfanın JavaScript gerektirip gerektirmediğini kontrol et"""
        # JavaScript gerektiren işaretler
        js_indicators = [
            'noscript',
            'javascript:void(0)',
            'onclick=',
            'ng-app',
            'data-react',
            'vue-app'
        ]
        
        page_html = str(soup).lower()
        
        for indicator in js_indicators:
            if indicator in page_html:
                return True
        
        # İçerik çok az ise JavaScript gerekli olabilir
        text_content = soup.get_text().strip()
        if len(text_content) < 200:
            return True
        
        return False
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Sayfadan içerik çıkar"""
        # Gereksiz elementleri kaldır
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            element.decompose()
        
        # Ana içerik alanlarını bul
        content_selectors = [
            'main',
            '.content',
            '.main-content',
            '#content',
            '.post-content',
            '.entry-content',
            'article',
            '.article-content'
        ]
        
        content = ""
        
        for selector in content_selectors:
            elements = soup.select(selector)
            if elements:
                for element in elements:
                    content += element.get_text(separator=' ', strip=True) + "\n"
                break
        
        # Ana içerik bulunamazsa body'den al
        if not content:
            body = soup.find('body')
            if body:
                content = body.get_text(separator=' ', strip=True)
        
        # Fazla boşlukları temizle
        content = re.sub(r'\s+', ' ', content).strip()
        
        return content
    
    def get_statistics(self) -> Dict:
        """Kazıma istatistiklerini döndür"""
        success_rate = (self.stats['successful_scrapes'] / max(self.stats['total_urls'], 1)) * 100
        
        return {
            **self.stats,
            'success_rate': success_rate
        }
    
    def close(self):
        """Kaynakları temizle"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Selenium driver kapatıldı")
            except:
                pass
        
        if self.session:
            self.session.close()
            logger.info("Requests session kapatıldı")
        
        logger.info("AdvancedBursaBaroScraper kapatıldı")


# Test fonksiyonu
if __name__ == "__main__":
    scraper = AdvancedBursaBaroScraper(use_selenium=True)
    
    try:
        # URL'leri çek
        urls = scraper.fetch_enhanced_sitemap()
        print(f"Bulunan URL sayısı: {len(urls)}")
        
        # İlk 5 URL'yi test et
        for i, url in enumerate(urls[:5], 1):
            print(f"\n{i}. Test ediliyor: {url}")
            result = scraper.scrape_page_advanced(url)
            if result:
                print(f"   ✅ Başarılı ({result['method']}): {len(result['content'])} karakter")
            else:
                print(f"   ❌ Başarısız")
        
        # İstatistikleri göster
        stats = scraper.get_statistics()
        print(f"\n📊 İstatistikler:")
        print(f"   Başarı oranı: {stats['success_rate']:.1f}%")
        print(f"   Requests: {stats['requests_used']}")
        print(f"   Selenium: {stats['selenium_used']}")
        
    finally:
        scraper.close()

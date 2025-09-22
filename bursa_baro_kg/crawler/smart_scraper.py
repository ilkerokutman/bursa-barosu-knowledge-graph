"""
Akıllı Web Scraper Modülü
Mevcut başarılı URL'lerden yola çıkarak daha fazla sayfa bulur
"""
import requests
from bs4 import BeautifulSoup
import time
import logging
from urllib.parse import urljoin, urlparse, parse_qs
from typing import List, Dict, Optional, Set
import sys
import os
import random
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
import threading

# Config dosyasını import etmek için path ekliyoruz
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import BASE_URL, REQUEST_TIMEOUT, REQUEST_DELAY

# Logging ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SmartBursaBaroScraper:
    """Akıllı Bursa Barosu web sitesi scraper'ı"""
    
    def __init__(self, max_workers=5):
        """Scraper'ı başlat"""
        self.max_workers = max_workers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'tr-TR,tr;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Ziyaret edilen URL'ler
        self.visited_urls: Set[str] = set()
        self.successful_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()
        
        # URL kuyruğu
        self.url_queue = Queue()
        
        # İstatistikler
        self.stats = {
            'total_discovered': 0,
            'total_attempted': 0,
            'successful_scrapes': 0,
            'failed_scrapes': 0,
            'duplicate_urls': 0,
            'invalid_urls': 0
        }
        
        logger.info("SmartBursaBaroScraper başlatıldı")
    
    def discover_all_urls(self) -> List[str]:
        """
        Tüm erişilebilir URL'leri keşfet
        """
        logger.info("URL keşfi başlatılıyor...")
        
        # Başlangıç URL'leri
        seed_urls = [
            BASE_URL,
            f"{BASE_URL}/tr",
            f"{BASE_URL}/tr/duyurular",
            f"{BASE_URL}/tr/haberler", 
            f"{BASE_URL}/tr/etkinlikler",
            f"{BASE_URL}/tr/basin-aciklamalari",
            f"{BASE_URL}/tr/mevzuat",
            f"{BASE_URL}/tr/komisyonlar",
            f"{BASE_URL}/tr/merkezler",
            f"{BASE_URL}/tr/hakkimizda",
            f"{BASE_URL}/tr/iletisim"
        ]
        
        # Seed URL'leri kuyruğa ekle
        for url in seed_urls:
            self._add_url_to_queue(url)
        
        # Breadth-first search ile URL keşfi
        discovered_urls = self._crawl_for_urls()
        
        logger.info(f"Toplam {len(discovered_urls)} URL keşfedildi")
        return list(discovered_urls)
    
    def _add_url_to_queue(self, url: str) -> bool:
        """URL'yi kuyruğa ekle"""
        # URL'yi normalize et
        url = self._normalize_url(url)
        
        # Geçersiz URL kontrolü
        if not self._is_valid_url(url):
            self.stats['invalid_urls'] += 1
            return False
        
        # Duplicate kontrolü
        if url in self.visited_urls:
            self.stats['duplicate_urls'] += 1
            return False
        
        self.url_queue.put(url)
        self.visited_urls.add(url)
        self.stats['total_discovered'] += 1
        return True
    
    def _normalize_url(self, url: str) -> str:
        """URL'yi normalize et"""
        # Fragment'ları kaldır
        if '#' in url:
            url = url.split('#')[0]
        
        # Trailing slash ekle/kaldır
        if url.endswith('/') and url != BASE_URL + '/':
            url = url.rstrip('/')
        
        return url
    
    def _is_valid_url(self, url: str) -> bool:
        """URL'nin geçerli olup olmadığını kontrol et"""
        try:
            parsed = urlparse(url)
            
            # Aynı domain kontrolü
            if parsed.netloc != urlparse(BASE_URL).netloc:
                return False
            
            # Dosya uzantısı kontrolü (sadece HTML sayfalar)
            path = parsed.path.lower()
            invalid_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.jpg', '.jpeg', '.png', '.gif', '.zip', '.rar']
            if any(path.endswith(ext) for ext in invalid_extensions):
                return False
            
            # Spam URL'ler
            spam_patterns = [
                'javascript:',
                'mailto:',
                'tel:',
                'ftp:',
                '#',
                'void(0)'
            ]
            if any(pattern in url.lower() for pattern in spam_patterns):
                return False
            
            return True
            
        except Exception:
            return False
    
    def _crawl_for_urls(self) -> Set[str]:
        """URL'leri crawl et"""
        discovered_urls = set()
        max_depth = 3  # Maksimum derinlik
        current_depth = 0
        
        while not self.url_queue.empty() and current_depth < max_depth:
            current_level_size = self.url_queue.qsize()
            logger.info(f"Derinlik {current_depth}: {current_level_size} URL işleniyor")
            
            # Mevcut seviyedeki tüm URL'leri işle
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                
                for _ in range(min(current_level_size, 50)):  # Maksimum 50 URL per level
                    if self.url_queue.empty():
                        break
                    
                    url = self.url_queue.get()
                    future = executor.submit(self._extract_links_from_page, url)
                    futures.append(future)
                
                # Sonuçları topla
                for future in as_completed(futures):
                    try:
                        page_url, links = future.result()
                        if links:
                            discovered_urls.add(page_url)
                            self.successful_urls.add(page_url)
                            
                            # Yeni linkleri kuyruğa ekle
                            for link in links:
                                self._add_url_to_queue(link)
                        else:
                            self.failed_urls.add(page_url)
                            
                    except Exception as e:
                        logger.warning(f"Future hatası: {e}")
            
            current_depth += 1
            time.sleep(1)  # Rate limiting
        
        return discovered_urls
    
    def _extract_links_from_page(self, url: str) -> tuple:
        """Sayfadan linkleri çıkar"""
        try:
            self.stats['total_attempted'] += 1
            
            # Rastgele gecikme
            time.sleep(random.uniform(0.5, 2.0))
            
            response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Linkleri çıkar
            links = set()
            for link_elem in soup.find_all('a', href=True):
                href = link_elem['href']
                full_url = urljoin(url, href)
                
                if self._is_valid_url(full_url):
                    links.add(full_url)
            
            # Pagination linkleri
            pagination_links = self._extract_pagination_links(soup, url)
            links.update(pagination_links)
            
            # Category/archive linkleri
            category_links = self._extract_category_links(soup, url)
            links.update(category_links)
            
            self.stats['successful_scrapes'] += 1
            logger.debug(f"✅ {url}: {len(links)} link bulundu")
            
            return url, links
            
        except requests.exceptions.RequestException as e:
            self.stats['failed_scrapes'] += 1
            logger.warning(f"❌ {url}: {e}")
            return url, None
        except Exception as e:
            self.stats['failed_scrapes'] += 1
            logger.warning(f"❌ {url}: Beklenmeyen hata - {e}")
            return url, None
    
    def _extract_pagination_links(self, soup: BeautifulSoup, base_url: str) -> Set[str]:
        """Pagination linklerini çıkar"""
        pagination_links = set()
        
        # Yaygın pagination selectors
        pagination_selectors = [
            '.pagination a',
            '.pager a',
            '.page-numbers a',
            'a[rel="next"]',
            'a[rel="prev"]',
            '.next-page',
            '.prev-page'
        ]
        
        for selector in pagination_selectors:
            for link in soup.select(selector):
                href = link.get('href')
                if href:
                    full_url = urljoin(base_url, href)
                    if self._is_valid_url(full_url):
                        pagination_links.add(full_url)
        
        # Sayfa numarası pattern'leri
        page_patterns = [
            r'sayfa=(\d+)',
            r'page=(\d+)',
            r'/sayfa/(\d+)',
            r'/page/(\d+)'
        ]
        
        for pattern in page_patterns:
            matches = re.findall(pattern, str(soup))
            for match in matches:
                try:
                    page_num = int(match)
                    for i in range(1, min(page_num + 5, 20)):  # Maksimum 20 sayfa
                        page_url = re.sub(pattern, f'sayfa={i}', base_url)
                        if self._is_valid_url(page_url):
                            pagination_links.add(page_url)
                except ValueError:
                    continue
        
        return pagination_links
    
    def _extract_category_links(self, soup: BeautifulSoup, base_url: str) -> Set[str]:
        """Kategori/arşiv linklerini çıkar"""
        category_links = set()
        
        # Kategori selectors
        category_selectors = [
            '.category-list a',
            '.archive-list a',
            '.menu a',
            '.nav a',
            '.sidebar a',
            '.widget a'
        ]
        
        for selector in category_selectors:
            for link in soup.select(selector):
                href = link.get('href')
                if href:
                    full_url = urljoin(base_url, href)
                    if self._is_valid_url(full_url):
                        category_links.add(full_url)
        
        return category_links
    
    def scrape_page_content(self, url: str) -> Optional[Dict]:
        """Sayfa içeriğini çek"""
        try:
            response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Title çıkar
            title_elem = soup.find('title')
            title = title_elem.get_text().strip() if title_elem else ''
            
            # İçerik çıkar
            content = self._extract_content(soup)
            
            if len(content) < 100:
                logger.warning(f"Çok kısa içerik: {url}")
                return None
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'timestamp': time.time()
            }
            
        except Exception as e:
            logger.warning(f"İçerik çekme hatası {url}: {e}")
            return None
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Sayfadan ana içeriği çıkar"""
        # Gereksiz elementleri kaldır
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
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
            '.article-content',
            '.page-content'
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
    
    def scrape_all_discovered_urls(self, urls: List[str]) -> List[Dict]:
        """Keşfedilen tüm URL'leri scrape et"""
        logger.info(f"Toplam {len(urls)} URL scrape ediliyor...")
        
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Tüm URL'leri submit et
            future_to_url = {
                executor.submit(self.scrape_page_content, url): url 
                for url in urls
            }
            
            # Sonuçları topla
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                        logger.info(f"✅ Scrape başarılı: {url}")
                    else:
                        logger.warning(f"❌ Scrape başarısız: {url}")
                        
                except Exception as e:
                    logger.error(f"❌ Scrape hatası {url}: {e}")
        
        logger.info(f"Toplam {len(results)} sayfa başarıyla scrape edildi")
        return results
    
    def get_statistics(self) -> Dict:
        """Scraping istatistiklerini döndür"""
        total_attempted = max(self.stats['total_attempted'], 1)
        success_rate = (self.stats['successful_scrapes'] / total_attempted) * 100
        
        return {
            **self.stats,
            'success_rate': success_rate,
            'unique_successful_urls': len(self.successful_urls),
            'unique_failed_urls': len(self.failed_urls)
        }
    
    def close(self):
        """Kaynakları temizle"""
        if self.session:
            self.session.close()
        logger.info("SmartBursaBaroScraper kapatıldı")


# Test fonksiyonu
if __name__ == "__main__":
    scraper = SmartBursaBaroScraper(max_workers=3)
    
    try:
        # URL'leri keşfet
        urls = scraper.discover_all_urls()
        print(f"Keşfedilen URL sayısı: {len(urls)}")
        
        # İlk 10 URL'yi scrape et
        sample_urls = urls[:10]
        results = scraper.scrape_all_discovered_urls(sample_urls)
        print(f"Başarıyla scrape edilen: {len(results)}")
        
        # İstatistikleri göster
        stats = scraper.get_statistics()
        print(f"Başarı oranı: {stats['success_rate']:.1f}%")
        
    finally:
        scraper.close()

#!/usr/bin/env python3
"""
Eksik sayfaları tespit edip, erişebildiklerini sisteme ekleyen script
"""
import asyncio
import aiohttp
import json
import sys
import os
from pathlib import Path
from datetime import datetime
import time

sys.path.append('bursa_baro_kg')

from bursa_baro_kg.crawler.advanced_scraper import AdvancedBursaBaroScraper
from bursa_baro_kg.nlp.processor import NLPProcessor
from bursa_baro_kg.graph.builder import GraphBuilder

class MissingPageRecovery:
    """Eksik sayfaları kurtarma sistemi"""
    
    def __init__(self):
        self.scraper = AdvancedBursaBaroScraper()
        self.nlp_processor = NLPProcessor()
        self.graph_builder = GraphBuilder()
        
        # Test edilecek URL'ler
        self.test_urls = [
            "https://bursabarosu.org.tr/tr/formlar",
            "https://bursabarosu.org.tr/tr/yonetim-kurulu", 
            "https://bursabarosu.org.tr/tr/disiplin-kurulu",
            "https://bursabarosu.org.tr/tr/denetleme-kurulu",
            "https://bursabarosu.org.tr/tr/komisyonlar",
            "https://bursabarosu.org.tr/tr/merkezler",
            "https://bursabarosu.org.tr/tr/avukat-haklari-merkezi",
            "https://bursabarosu.org.tr/tr/egitim-merkezi",
            "https://bursabarosu.org.tr/tr/kadin-haklari-merkezi",
            "https://bursabarosu.org.tr/tr/genc-avukatlar-merkezi",
            "https://bursabarosu.org.tr/tr/haber",
            "https://bursabarosu.org.tr/tr/duyuru",
            "https://bursabarosu.org.tr/tr/etkinlik",
            "https://bursabarosu.org.tr/tr/basin-aciklama",
            "https://bursabarosu.org.tr/tr/iletisim",
            "https://bursabarosu.org.tr/tr/avukat-ara",
            "https://bursabarosu.org.tr/tr/stajyer-avukat",
            "https://bursabarosu.org.tr/tr/avukatlik-kanunu",
            "https://bursabarosu.org.tr/tr/mevzuat",
            # Ek URL'ler
            "https://bursabarosu.org.tr/tr/baro-tarihcemiz",
            "https://bursabarosu.org.tr/tr/baro-meclisi",
            "https://bursabarosu.org.tr/tr/personel",
            "https://bursabarosu.org.tr/tr/temsilcilikler"
        ]
        
        self.successful_pages = []
        self.failed_pages = []
        
    async def test_url_access(self, url: str) -> dict:
        """URL erişimini test et"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    status = response.status
                    content_length = len(await response.text())
                    
                    return {
                        'url': url,
                        'status': status,
                        'content_length': content_length,
                        'accessible': status == 200 and content_length > 1000
                    }
        except Exception as e:
            return {
                'url': url,
                'status': 0,
                'content_length': 0,
                'accessible': False,
                'error': str(e)
            }
    
    def scrape_accessible_page(self, url: str) -> dict:
        """Erişilebilir sayfayı scrape et"""
        try:
            result = self.scraper.scrape_page_advanced(url)
            if result and result.get('content'):
                return {
                    'url': url,
                    'title': result.get('title', ''),
                    'content': result.get('content', ''),
                    'success': True,
                    'content_length': len(result.get('content', ''))
                }
            else:
                return {'url': url, 'success': False, 'error': 'İçerik boş'}
        except Exception as e:
            return {'url': url, 'success': False, 'error': str(e)}
    
    def process_page_content(self, page_data: dict) -> dict:
        """Sayfa içeriğini NLP ile işle"""
        try:
            # NLP işleme - sadece text parametresi
            nlp_result = self.nlp_processor.process_text(page_data['content'])
            
            return {
                'url': page_data['url'],
                'title': page_data['title'],
                'entities': nlp_result.get('entities', []),
                'relationships': nlp_result.get('relationships', []),
                'entity_count': len(nlp_result.get('entities', [])),
                'relationship_count': len(nlp_result.get('relationships', [])),
                'processing_success': True
            }
        except Exception as e:
            return {
                'url': page_data['url'],
                'processing_success': False,
                'error': str(e)
            }
    
    def add_to_graph(self, processed_data: dict) -> dict:
        """İşlenmiş veriyi grafa ekle"""
        try:
            # Graf'a doküman olarak ekle
            self.graph_builder.add_document_to_graph(
                url=processed_data['url'],
                title=processed_data['title'],
                content="",  # İçerik zaten işlendi
                entities=processed_data['entities'],
                relationships=processed_data['relationships']
            )
            
            return {
                'url': processed_data['url'],
                'graph_success': True,
                'entities_added': len(processed_data['entities']),
                'relationships_added': len(processed_data['relationships'])
            }
        except Exception as e:
            return {
                'url': processed_data['url'],
                'graph_success': False,
                'error': str(e)
            }
    
    async def recover_missing_pages(self):
        """Ana kurtarma işlemi"""
        print("🔄 EKSİK SAYFA KURTARMA İŞLEMİ BAŞLATILIYOR")
        print("=" * 60)
        
        # 1. Tüm URL'leri test et
        print("\n📋 1. ADIM: URL ERİŞİM TESTİ")
        print("-" * 40)
        
        accessible_urls = []
        
        for i, url in enumerate(self.test_urls, 1):
            print(f"🔍 {i:2d}/{len(self.test_urls)} Test: {url}")
            
            access_result = await self.test_url_access(url)
            
            if access_result['accessible']:
                print(f"   ✅ Erişilebilir ({access_result['content_length']:,} byte)")
                accessible_urls.append(url)
            else:
                status = access_result.get('status', 0)
                error = access_result.get('error', f'HTTP {status}')
                print(f"   ❌ Erişilemiyor: {error}")
                self.failed_pages.append(access_result)
        
        print(f"\n📊 Erişilebilir URL sayısı: {len(accessible_urls)}")
        
        if not accessible_urls:
            print("❌ Hiç erişilebilir URL bulunamadı!")
            return
        
        # 2. Erişilebilir sayfaları scrape et
        print(f"\n📋 2. ADIM: SAYFA İÇERİK ÇIKARIMI")
        print("-" * 40)
        
        scraped_pages = []
        
        for i, url in enumerate(accessible_urls, 1):
            print(f"🤖 {i:2d}/{len(accessible_urls)} Scraping: {url}")
            
            scrape_result = self.scrape_accessible_page(url)
            
            if scrape_result['success']:
                content_len = scrape_result['content_length']
                print(f"   ✅ Başarılı ({content_len:,} karakter)")
                scraped_pages.append(scrape_result)
                
                # Ham veriyi kaydet
                self.save_raw_data(scrape_result)
            else:
                error = scrape_result.get('error', 'Bilinmeyen hata')
                print(f"   ❌ Başarısız: {error}")
        
        print(f"\n📊 Başarılı scraping: {len(scraped_pages)} sayfa")
        
        # 3. NLP işleme
        print(f"\n📋 3. ADIM: NLP İŞLEME")
        print("-" * 40)
        
        processed_pages = []
        
        for i, page_data in enumerate(scraped_pages, 1):
            print(f"🧠 {i:2d}/{len(scraped_pages)} İşleniyor: {page_data['url']}")
            
            nlp_result = self.process_page_content(page_data)
            
            if nlp_result['processing_success']:
                entities = nlp_result['entity_count']
                relations = nlp_result['relationship_count']
                print(f"   ✅ Başarılı ({entities} varlık, {relations} ilişki)")
                processed_pages.append(nlp_result)
                
                # İşlenmiş veriyi kaydet
                self.save_processed_data(nlp_result)
            else:
                error = nlp_result.get('error', 'Bilinmeyen hata')
                print(f"   ❌ Başarısız: {error}")
        
        print(f"\n📊 Başarılı NLP işleme: {len(processed_pages)} sayfa")
        
        # 4. Graf'a ekleme
        print(f"\n📋 4. ADIM: GRAF'A EKLEME")
        print("-" * 40)
        
        total_entities = 0
        total_relationships = 0
        
        for i, processed_data in enumerate(processed_pages, 1):
            print(f"📊 {i:2d}/{len(processed_pages)} Graf'a ekleniyor: {processed_data['url']}")
            
            graph_result = self.add_to_graph(processed_data)
            
            if graph_result['graph_success']:
                entities_added = graph_result['entities_added']
                relations_added = graph_result['relationships_added']
                print(f"   ✅ Başarılı ({entities_added} varlık, {relations_added} ilişki)")
                
                total_entities += entities_added
                total_relationships += relations_added
                self.successful_pages.append(graph_result)
            else:
                error = graph_result.get('error', 'Bilinmeyen hata')
                print(f"   ❌ Başarısız: {error}")
        
        # 5. Özet rapor
        print(f"\n🎉 KURTARMA İŞLEMİ TAMAMLANDI!")
        print("=" * 60)
        print(f"📊 ÖZET:")
        print(f"   🔍 Test edilen URL: {len(self.test_urls)}")
        print(f"   ✅ Erişilebilir URL: {len(accessible_urls)}")
        print(f"   🤖 Başarılı scraping: {len(scraped_pages)}")
        print(f"   🧠 Başarılı NLP işleme: {len(processed_pages)}")
        print(f"   📊 Graf'a eklenen sayfa: {len(self.successful_pages)}")
        print(f"   👤 Toplam yeni varlık: {total_entities}")
        print(f"   🔗 Toplam yeni ilişki: {total_relationships}")
        
        # Başarılı sayfaları listele
        if self.successful_pages:
            print(f"\n✅ BAŞARILI SAYFALAR:")
            for page in self.successful_pages:
                print(f"   • {page['url']}")
        
        # Başarısız sayfaları listele
        if self.failed_pages:
            print(f"\n❌ BAŞARISIZ SAYFALAR:")
            for page in self.failed_pages[:5]:  # İlk 5'ini göster
                error = page.get('error', f"HTTP {page.get('status', 0)}")
                print(f"   • {page['url']} - {error}")
    
    def save_raw_data(self, scrape_result: dict):
        """Ham veriyi kaydet"""
        try:
            raw_dir = Path("bursa_baro_kg/data/raw")
            raw_dir.mkdir(parents=True, exist_ok=True)
            
            # URL'den dosya adı oluştur
            url_part = scrape_result['url'].replace('https://', '').replace('/', '_')
            filename = f"recovered_{url_part}.json"
            
            file_path = raw_dir / filename
            
            data = {
                'url': scrape_result['url'],
                'title': scrape_result['title'],
                'content': scrape_result['content'],
                'timestamp': time.time(),
                'recovery_date': datetime.now().isoformat(),
                'scrape_index': 999  # Kurtarma işlemi işareti
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"❌ Ham veri kaydetme hatası: {e}")
    
    def save_processed_data(self, nlp_result: dict):
        """İşlenmiş veriyi kaydet"""
        try:
            processed_dir = Path("bursa_baro_kg/data/processed")
            processed_dir.mkdir(parents=True, exist_ok=True)
            
            # URL'den dosya adı oluştur
            url_part = nlp_result['url'].replace('https://', '').replace('/', '_')
            filename = f"recovered_{url_part}.json"
            
            file_path = processed_dir / filename
            
            data = {
                'url': nlp_result['url'],
                'title': nlp_result['title'],
                'entities': nlp_result['entities'],
                'relationships': nlp_result['relationships'],
                'entity_count': nlp_result['entity_count'],
                'relationship_count': nlp_result['relationship_count'],
                'processing_date': datetime.now().isoformat(),
                'recovery_flag': True
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"❌ İşlenmiş veri kaydetme hatası: {e}")
    
    def close(self):
        """Kaynakları temizle"""
        self.scraper.close()

async def main():
    """Ana fonksiyon"""
    recovery = MissingPageRecovery()
    
    try:
        await recovery.recover_missing_pages()
    finally:
        recovery.close()

if __name__ == "__main__":
    asyncio.run(main())

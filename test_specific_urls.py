#!/usr/bin/env python3
"""
Belirli URL'leri test eden script
"""
import asyncio
import aiohttp
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.crawler.advanced_scraper import AdvancedBursaBaroScraper

async def test_specific_urls():
    """Belirli URL'leri test et"""
    
    test_urls = [
        "https://bursabarosu.org.tr/tr/formlar",
        "https://bursabarosu.org.tr/tr/yonetim-kurulu", 
        "https://bursabarosu.org.tr/tr/komisyonlar",
        "https://bursabarosu.org.tr/tr/merkezler",
        "https://bursabarosu.org.tr/tr/avukat-haklari-merkezi"
    ]
    
    print("🧪 ÖZEL URL TESTİ")
    print("=" * 50)
    
    scraper = AdvancedBursaBaroScraper()
    
    for url in test_urls:
        print(f"\n🔍 Test ediliyor: {url}")
        
        try:
            # Önce basit HTTP isteği
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    status = response.status
                    content_length = len(await response.text())
                    
                    print(f"   📊 HTTP Status: {status}")
                    print(f"   📏 İçerik Boyutu: {content_length:,} byte")
                    
                    if status == 200 and content_length > 1000:
                        print("   ✅ Erişilebilir ve içerik var")
                        
                        # Şimdi scraper ile test et
                        try:
                            result = scraper.scrape_page_advanced(url)
                            if result and result.get('content'):
                                print(f"   🤖 Scraper Başarılı: {len(result['content'])} karakter")
                                print(f"   📋 Başlık: {result.get('title', 'Yok')[:50]}...")
                            else:
                                print("   ❌ Scraper başarısız - içerik boş")
                        except Exception as e:
                            print(f"   ❌ Scraper hatası: {e}")
                    else:
                        print(f"   ❌ Erişim sorunu - Status: {status}")
                        
        except Exception as e:
            print(f"   ❌ Bağlantı hatası: {e}")
    
    scraper.close()

if __name__ == "__main__":
    asyncio.run(test_specific_urls())

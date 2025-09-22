#!/usr/bin/env python3
"""
Bursa Barosu sitesinin kapsamlı analizi ve zenginleştirme önerileri
"""
import asyncio
import aiohttp
import sys
import os
import time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import json
from pathlib import Path

sys.path.append('bursa_baro_kg')

class ComprehensiveSiteAnalyzer:
    """Bursa Barosu sitesinin kapsamlı analizi"""
    
    def __init__(self):
        self.base_url = "https://bursabarosu.org.tr"
        self.discovered_urls = set()
        self.accessible_urls = []
        self.inaccessible_urls = []
        self.content_types = {}
        self.performance_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_response_time': 0,
            'total_response_time': 0
        }
        
    async def discover_all_urls(self):
        """Sitedeki tüm URL'leri keşfet"""
        print("🔍 SİTE URL KEŞFİ BAŞLATILIYOR")
        print("=" * 50)
        
        # Ana sayfa ve bilinen ana bölümlerden başla
        seed_urls = [
            f"{self.base_url}/tr",
            f"{self.base_url}/tr/baro-tarihcemiz",
            f"{self.base_url}/tr/komisyonlar", 
            f"{self.base_url}/tr/merkezler",
            f"{self.base_url}/tr/haber",
            f"{self.base_url}/tr/duyuru",
            f"{self.base_url}/tr/etkinlik",
            f"{self.base_url}/tr/mevzuat",
            f"{self.base_url}/tr/formlar",
            f"{self.base_url}/tr/iletisim"
        ]
        
        # BFS ile URL keşfi
        to_visit = seed_urls.copy()
        visited = set()
        
        async with aiohttp.ClientSession() as session:
            while to_visit and len(visited) < 200:  # Max 200 URL
                current_url = to_visit.pop(0)
                
                if current_url in visited:
                    continue
                    
                visited.add(current_url)
                print(f"🔍 Keşfediliyor: {current_url}")
                
                try:
                    start_time = time.time()
                    async with session.get(current_url, timeout=10) as response:
                        response_time = time.time() - start_time
                        self.performance_stats['total_requests'] += 1
                        self.performance_stats['total_response_time'] += response_time
                        
                        if response.status == 200:
                            self.performance_stats['successful_requests'] += 1
                            content = await response.text()
                            
                            # İçerik tipini belirle
                            content_type = self.classify_content(content, current_url)
                            self.content_types[current_url] = content_type
                            
                            # Yeni URL'leri bul
                            new_urls = self.extract_urls(content, current_url)
                            for url in new_urls:
                                if url not in visited and url not in to_visit:
                                    to_visit.append(url)
                            
                            self.accessible_urls.append({
                                'url': current_url,
                                'status': response.status,
                                'content_length': len(content),
                                'response_time': response_time,
                                'content_type': content_type
                            })
                            
                        else:
                            self.performance_stats['failed_requests'] += 1
                            self.inaccessible_urls.append({
                                'url': current_url,
                                'status': response.status,
                                'error': f'HTTP {response.status}'
                            })
                            
                except Exception as e:
                    self.performance_stats['failed_requests'] += 1
                    self.inaccessible_urls.append({
                        'url': current_url,
                        'status': 0,
                        'error': str(e)
                    })
                
                # Rate limiting
                await asyncio.sleep(0.5)
        
        # Performans istatistiklerini hesapla
        if self.performance_stats['total_requests'] > 0:
            self.performance_stats['avg_response_time'] = (
                self.performance_stats['total_response_time'] / 
                self.performance_stats['total_requests']
            )
    
    def classify_content(self, content: str, url: str) -> str:
        """İçerik tipini sınıflandır"""
        content_lower = content.lower()
        
        if 'haber' in url or 'news' in content_lower:
            return 'HABER'
        elif 'duyuru' in url or 'announcement' in content_lower:
            return 'DUYURU'
        elif 'etkinlik' in url or 'event' in content_lower:
            return 'ETKİNLİK'
        elif 'komisyon' in url or 'commission' in content_lower:
            return 'KOMİSYON'
        elif 'merkez' in url or 'center' in content_lower:
            return 'MERKEZ'
        elif 'form' in url or 'başvuru' in content_lower:
            return 'FORM'
        elif 'mevzuat' in url or 'kanun' in content_lower:
            return 'MEVZUAT'
        elif 'tarihçe' in url or 'history' in content_lower:
            return 'TARİHÇE'
        elif 'iletişim' in url or 'contact' in content_lower:
            return 'İLETİŞİM'
        else:
            return 'GENEL'
    
    def extract_urls(self, content: str, base_url: str) -> list:
        """HTML içeriğinden URL'leri çıkar"""
        try:
            soup = BeautifulSoup(content, 'html.parser')
            urls = []
            
            # Tüm linkleri bul
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(base_url, href)
                
                # Sadece Bursa Barosu sitesi linklerini al
                if 'bursabarosu.org.tr' in full_url and '/tr/' in full_url:
                    # Gereksiz parametreleri temizle
                    clean_url = full_url.split('?')[0].split('#')[0]
                    urls.append(clean_url)
            
            return list(set(urls))  # Tekrarları kaldır
            
        except Exception as e:
            return []
    
    def analyze_content_gaps(self):
        """İçerik boşluklarını analiz et"""
        print(f"\n📊 İÇERİK BOŞLUK ANALİZİ")
        print("-" * 40)
        
        # İçerik türlerine göre grupla
        content_stats = {}
        for url_data in self.accessible_urls:
            content_type = url_data['content_type']
            if content_type not in content_stats:
                content_stats[content_type] = []
            content_stats[content_type].append(url_data)
        
        print("📋 İçerik Türü Dağılımı:")
        for content_type, urls in content_stats.items():
            avg_size = sum(u['content_length'] for u in urls) / len(urls)
            print(f"   {content_type}: {len(urls)} sayfa (ort. {avg_size:,.0f} byte)")
        
        # Eksik içerik türlerini belirle
        expected_types = ['HABER', 'DUYURU', 'ETKİNLİK', 'KOMİSYON', 'MERKEZ', 'FORM', 'MEVZUAT']
        missing_types = [t for t in expected_types if t not in content_stats]
        
        if missing_types:
            print(f"\n❌ Eksik İçerik Türleri: {', '.join(missing_types)}")
        else:
            print(f"\n✅ Tüm ana içerik türleri mevcut")
    
    def generate_enrichment_recommendations(self):
        """Zenginleştirme önerilerini oluştur"""
        print(f"\n🚀 ZENGİNLEŞTİRME ÖNERİLERİ")
        print("=" * 50)
        
        total_accessible = len(self.accessible_urls)
        total_inaccessible = len(self.inaccessible_urls)
        success_rate = (total_accessible / (total_accessible + total_inaccessible)) * 100
        
        print(f"📊 Mevcut Durum:")
        print(f"   ✅ Erişilebilir: {total_accessible} sayfa")
        print(f"   ❌ Erişilemeyen: {total_inaccessible} sayfa")
        print(f"   📈 Başarı Oranı: {success_rate:.1f}%")
        
        # Öncelikli sayfaları belirle
        high_value_pages = [p for p in self.accessible_urls 
                           if p['content_length'] > 10000 and 
                           p['content_type'] in ['KOMİSYON', 'MERKEZ', 'MEVZUAT', 'TARİHÇE']]
        
        print(f"\n🎯 Yüksek Değerli Sayfalar ({len(high_value_pages)} adet):")
        for page in high_value_pages[:10]:
            content_type = page['content_type']
            size = page['content_length']
            url_name = page['url'].split('/')[-1]
            print(f"   📄 {url_name} ({content_type}, {size:,} byte)")
        
        # Performans analizi
        avg_response = self.performance_stats['avg_response_time']
        print(f"\n⚡ Performans Durumu:")
        print(f"   🕐 Ortalama Yanıt Süresi: {avg_response:.2f}s")
        print(f"   📊 Başarılı İstek: {self.performance_stats['successful_requests']}")
        print(f"   ❌ Başarısız İstek: {self.performance_stats['failed_requests']}")
        
        # Öneriler
        print(f"\n💡 ÖNERİLER:")
        
        if success_rate < 80:
            print("   🔧 1. Crawler'ı geliştir - başarı oranı düşük")
        
        if len(high_value_pages) > 20:
            print("   📚 2. Yüksek değerli sayfaları öncelikle işle")
        
        if avg_response > 2.0:
            print("   ⚡ 3. Paralel işleme artır - yanıt süreleri yavaş")
        
        print("   🧠 4. NLP modelini güçlendir (Transformers ekle)")
        print("   🔗 5. İlişki çıkarımını artır (mREBEL modeli)")
        print("   📊 6. Real-time güncelleme sistemi ekle")
        print("   🌐 7. Çoklu dil desteği (İngilizce sayfalar)")
        
        return {
            'total_accessible': total_accessible,
            'high_value_pages': len(high_value_pages),
            'success_rate': success_rate,
            'avg_response_time': avg_response,
            'recommendations': self.get_specific_recommendations()
        }
    
    def get_specific_recommendations(self):
        """Spesifik öneriler"""
        recommendations = []
        
        # İçerik bazlı öneriler
        content_counts = {}
        for page in self.accessible_urls:
            ct = page['content_type']
            content_counts[ct] = content_counts.get(ct, 0) + 1
        
        if content_counts.get('HABER', 0) > 10:
            recommendations.append("Haber arşivi için zaman serisi analizi ekle")
        
        if content_counts.get('KOMİSYON', 0) > 5:
            recommendations.append("Komisyon üyeleri için kişi-kurum ilişki ağı oluştur")
        
        if content_counts.get('MEVZUAT', 0) > 3:
            recommendations.append("Hukuki metinler için özel NER modeli kullan")
        
        # Performans bazlı öneriler
        large_pages = [p for p in self.accessible_urls if p['content_length'] > 50000]
        if len(large_pages) > 5:
            recommendations.append("Büyük sayfalar için chunk-based işleme ekle")
        
        return recommendations
    
    def save_analysis_results(self):
        """Analiz sonuçlarını kaydet"""
        results = {
            'timestamp': time.time(),
            'accessible_urls': self.accessible_urls,
            'inaccessible_urls': self.inaccessible_urls,
            'content_types': self.content_types,
            'performance_stats': self.performance_stats,
            'recommendations': self.get_specific_recommendations()
        }
        
        output_file = Path("site_analysis_results.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 Analiz sonuçları kaydedildi: {output_file}")
        return output_file

async def main():
    """Ana analiz fonksiyonu"""
    analyzer = ComprehensiveSiteAnalyzer()
    
    try:
        # URL keşfi ve analiz
        await analyzer.discover_all_urls()
        
        # İçerik analizi
        analyzer.analyze_content_gaps()
        
        # Öneriler
        recommendations = analyzer.generate_enrichment_recommendations()
        
        # Sonuçları kaydet
        analyzer.save_analysis_results()
        
        return recommendations
        
    except Exception as e:
        print(f"❌ Analiz hatası: {e}")
        return None

if __name__ == "__main__":
    results = asyncio.run(main())

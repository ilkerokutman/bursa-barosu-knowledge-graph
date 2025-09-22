#!/usr/bin/env python3
"""
Bursa Barosu web kazıma işleminde başarısız olan URL'leri analiz eder
"""
import json
import os
from pathlib import Path

def analyze_failed_urls():
    """Başarısız URL'leri analiz et"""
    
    print("🔍 BAŞARISIZ URL ANALİZİ")
    print("=" * 60)
    
    # Raw data klasörünü kontrol et
    raw_data_dir = Path("bursa_baro_kg/data/raw")
    
    if not raw_data_dir.exists():
        print("❌ Raw data klasörü bulunamadı")
        return
    
    # Tüm JSON dosyalarını oku
    successful_urls = set()
    failed_urls = []
    empty_files = []
    
    for json_file in raw_data_dir.glob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Dosya boyutunu kontrol et
            file_size = json_file.stat().st_size
            
            if file_size < 100:  # 100 byte'tan küçük dosyalar muhtemelen boş
                empty_files.append({
                    'file': json_file.name,
                    'size': file_size,
                    'url': data.get('url', 'Bilinmiyor')
                })
            elif 'url' in data:
                successful_urls.add(data['url'])
                
        except Exception as e:
            print(f"❌ Dosya okuma hatası {json_file.name}: {e}")
    
    print(f"✅ Başarılı URL sayısı: {len(successful_urls)}")
    print(f"❌ Boş/küçük dosya sayısı: {len(empty_files)}")
    
    # Boş dosyaları göster
    if empty_files:
        print(f"\n📋 BOŞ/KÜÇÜK DOSYALAR (İlk 10):")
        for i, file_info in enumerate(empty_files[:10]):
            print(f"   {i+1}. {file_info['file']} ({file_info['size']} byte)")
            print(f"      URL: {file_info['url']}")
    
    # Bilinen Bursa Barosu URL'lerini kontrol et
    known_bursa_urls = [
        "https://www.bursabarosu.org.tr/tr/baro-tarihcemiz",
        "https://www.bursabarosu.org.tr/tr/yonetim-kurulu",
        "https://www.bursabarosu.org.tr/tr/disiplin-kurulu", 
        "https://www.bursabarosu.org.tr/tr/denetleme-kurulu",
        "https://www.bursabarosu.org.tr/tr/komisyonlar",
        "https://www.bursabarosu.org.tr/tr/merkezler",
        "https://www.bursabarosu.org.tr/tr/avukat-haklari-merkezi",
        "https://www.bursabarosu.org.tr/tr/egitim-merkezi",
        "https://www.bursabarosu.org.tr/tr/kadin-haklari-merkezi",
        "https://www.bursabarosu.org.tr/tr/genc-avukatlar-merkezi",
        "https://www.bursabarosu.org.tr/tr/haber",
        "https://www.bursabarosu.org.tr/tr/duyuru",
        "https://www.bursabarosu.org.tr/tr/etkinlik",
        "https://www.bursabarosu.org.tr/tr/basin-aciklama",
        "https://www.bursabarosu.org.tr/tr/iletisim",
        "https://www.bursabarosu.org.tr/tr/avukat-ara",
        "https://www.bursabarosu.org.tr/tr/stajyer-avukat",
        "https://www.bursabarosu.org.tr/tr/avukatlik-kanunu",
        "https://www.bursabarosu.org.tr/tr/mevzuat",
        "https://www.bursabarosu.org.tr/tr/formlar"
    ]
    
    print(f"\n🎯 BİLİNEN BURSA BAROSU URL'LERİ ANALİZİ:")
    missing_urls = []
    
    for url in known_bursa_urls:
        if url not in successful_urls:
            missing_urls.append(url)
            print(f"   ❌ Eksik: {url}")
        else:
            print(f"   ✅ Mevcut: {url}")
    
    print(f"\n📊 ÖZET:")
    print(f"   🎯 Bilinen URL'ler: {len(known_bursa_urls)}")
    print(f"   ✅ Kazınan URL'ler: {len(known_bursa_urls) - len(missing_urls)}")
    print(f"   ❌ Eksik URL'ler: {len(missing_urls)}")
    print(f"   📈 Başarı oranı: {((len(known_bursa_urls) - len(missing_urls)) / len(known_bursa_urls) * 100):.1f}%")
    
    # Eksik URL'lerden örnekler
    if missing_urls:
        print(f"\n🔍 EKSİK URL ÖRNEKLERİ:")
        for i, url in enumerate(missing_urls[:5]):
            print(f"   {i+1}. {url}")
            
        # Bu URL'leri test etmeyi öner
        print(f"\n💡 ÖNERİ:")
        print("Bu URL'leri manuel olarak test edebilirsiniz:")
        for url in missing_urls[:3]:
            print(f"   curl -I \"{url}\"")

if __name__ == "__main__":
    analyze_failed_urls()

#!/usr/bin/env python3
"""
Tam Web Kazıma Scripti
Akıllı scraper ile tüm sayfaları çeker ve işler
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.crawler.smart_scraper import SmartBursaBaroScraper
from bursa_baro_kg.nlp.processor import NLPProcessor
from bursa_baro_kg.graph.builder import GraphBuilder
from colorama import Fore, Style, init
import json
import time
from datetime import datetime

# Colorama'yı başlat
init(autoreset=True)

def run_complete_crawling():
    """Tam web kazıma işlemini çalıştır"""
    
    print(f"{Fore.CYAN}{'='*70}")
    print(f"{Fore.CYAN}🚀 TAM WEB KAZIMA VE İŞLEME PROJESİ")
    print(f"{Fore.CYAN}{'='*70}")
    
    start_time = time.time()
    
    # 1. Akıllı scraper ile URL keşfi
    print(f"\n{Fore.YELLOW}📡 1. AŞAMA: URL KEŞFİ")
    print("-" * 50)
    
    scraper = SmartBursaBaroScraper(max_workers=5)
    
    try:
        # URL'leri keşfet
        print(f"{Fore.WHITE}🔍 URL'ler keşfediliyor...")
        discovered_urls = scraper.discover_all_urls()
        
        print(f"{Fore.GREEN}✅ Toplam {len(discovered_urls)} URL keşfedildi")
        
        # Keşif istatistikleri
        stats = scraper.get_statistics()
        print(f"{Fore.WHITE}📊 Keşif İstatistikleri:")
        print(f"{Fore.WHITE}   • Denenen: {stats['total_attempted']}")
        print(f"{Fore.WHITE}   • Başarılı: {stats['successful_scrapes']}")
        print(f"{Fore.WHITE}   • Başarı oranı: {stats['success_rate']:.1f}%")
        
        # 2. İçerik çekme
        print(f"\n{Fore.YELLOW}📥 2. AŞAMA: İÇERİK ÇEKME")
        print("-" * 50)
        
        print(f"{Fore.WHITE}📄 {len(discovered_urls)} sayfa içeriği çekiliyor...")
        scraped_data = scraper.scrape_all_discovered_urls(discovered_urls)
        
        print(f"{Fore.GREEN}✅ {len(scraped_data)} sayfa başarıyla çekildi")
        
        # Çekilen veriyi kaydet
        raw_data_dir = "bursa_baro_kg/data/raw"
        os.makedirs(raw_data_dir, exist_ok=True)
        
        for i, data in enumerate(scraped_data):
            filename = f"smart_crawl_{i:03d}.json"
            filepath = os.path.join(raw_data_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"{Fore.WHITE}💾 Ham veri kaydedildi: {raw_data_dir}")
        
    finally:
        scraper.close()
    
    # 3. NLP İşleme
    print(f"\n{Fore.YELLOW}🧠 3. AŞAMA: NLP İŞLEME")
    print("-" * 50)
    
    processor = NLPProcessor()
    processed_data = []
    
    print(f"{Fore.WHITE}⚙️ {len(scraped_data)} sayfa NLP ile işleniyor...")
    
    for i, data in enumerate(scraped_data, 1):
        print(f"{Fore.WHITE}   {i}/{len(scraped_data)}: {data['url']}")
        
        try:
            # Metni işle
            result = processor.process_text(data['content'])
            
            # Sonucu kaydet
            processed_result = {
                'url': data['url'],
                'title': data['title'],
                'original_content': data['content'],
                'entities': result['entities'],
                'relationships': result['relationships'],
                'fuzzy_merge_log': result.get('fuzzy_merge_log', []),
                'processing_timestamp': time.time()
            }
            
            processed_data.append(processed_result)
            
            print(f"{Fore.GREEN}      ✅ {len(result['entities'])} varlık, {len(result['relationships'])} ilişki")
            
        except Exception as e:
            print(f"{Fore.RED}      ❌ İşleme hatası: {e}")
    
    # İşlenmiş veriyi kaydet
    processed_data_dir = "bursa_baro_kg/data/processed"
    os.makedirs(processed_data_dir, exist_ok=True)
    
    for i, data in enumerate(processed_data):
        filename = f"smart_processed_{i:03d}.json"
        filepath = os.path.join(processed_data_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"{Fore.GREEN}✅ {len(processed_data)} sayfa NLP ile işlendi")
    print(f"{Fore.WHITE}💾 İşlenmiş veri kaydedildi: {processed_data_dir}")
    
    # 4. Graf Oluşturma
    print(f"\n{Fore.YELLOW}🗄️ 4. AŞAMA: GRAF OLUŞTURMA")
    print("-" * 50)
    
    try:
        graph_builder = GraphBuilder()
        
        print(f"{Fore.WHITE}🔗 Graf veritabanına veri ekleniyor...")
        
        total_entities = 0
        total_relationships = 0
        
        for data in processed_data:
            try:
                # Varlıkları ve ilişkileri grafa ekle
                graph_builder.add_document_to_graph(
                    url=data['url'],
                    title=data['title'],
                    content=data['original_content'],
                    entities=data['entities'],
                    relationships=data['relationships']
                )
                
                total_entities += len(data['entities'])
                total_relationships += len(data['relationships'])
                
            except Exception as e:
                print(f"{Fore.RED}      ❌ Graf ekleme hatası {data['url']}: {e}")
        
        # Graf istatistikleri
        final_stats = graph_builder.get_statistics()
        
        print(f"{Fore.GREEN}✅ Graf oluşturma tamamlandı")
        print(f"{Fore.WHITE}📊 Graf İstatistikleri:")
        print(f"{Fore.WHITE}   • Toplam düğüm: {final_stats.get('total_nodes', 'N/A')}")
        print(f"{Fore.WHITE}   • Toplam ilişki: {final_stats.get('total_relationships', 'N/A')}")
        
        graph_builder.close()
        
    except Exception as e:
        print(f"{Fore.RED}❌ Graf oluşturma hatası: {e}")
    
    # 5. Özet Rapor
    print(f"\n{Fore.CYAN}📋 ÖZET RAPOR")
    print("=" * 70)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    print(f"{Fore.WHITE}⏱️ Toplam süre: {total_time/60:.1f} dakika")
    print(f"{Fore.WHITE}🌐 Keşfedilen URL: {len(discovered_urls)}")
    print(f"{Fore.WHITE}📄 Çekilen sayfa: {len(scraped_data)}")
    print(f"{Fore.WHITE}⚙️ İşlenen sayfa: {len(processed_data)}")
    print(f"{Fore.WHITE}🧠 Toplam varlık: {total_entities}")
    print(f"{Fore.WHITE}🔗 Toplam ilişki: {total_relationships}")
    
    # Fuzzy matching istatistikleri
    total_merges = sum(len(data.get('fuzzy_merge_log', [])) for data in processed_data)
    print(f"{Fore.WHITE}🔄 Fuzzy birleştirme: {total_merges} grup")
    
    print(f"\n{Fore.GREEN}🎉 TAM WEB KAZIMA PROJESİ TAMAMLANDI!")
    print(f"{Fore.WHITE}🌐 Neo4j Browser: http://localhost:7474")
    print(f"{Fore.WHITE}🔍 Arama testi: python3 test_search.py")

if __name__ == "__main__":
    try:
        run_complete_crawling()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠️ İşlem kullanıcı tarafından durduruldu")
    except Exception as e:
        print(f"\n{Fore.RED}❌ Beklenmeyen hata: {e}")
        import traceback
        traceback.print_exc()

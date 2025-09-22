#!/usr/bin/env python3
"""
Web Kazıma Sonuçları Analizi
Çekilen veri miktarını ve kapsamını analiz eder
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.search.engine import SemanticSearchEngine
from colorama import Fore, Style, init
import json

# Colorama'yı başlat
init(autoreset=True)

def analyze_crawling_results():
    """Web kazıma sonuçlarını analiz et"""
    
    print(f"{Fore.CYAN}{'='*70}")
    print(f"{Fore.CYAN}📊 WEB KAZIMA SONUÇLARI ANALİZİ")
    print(f"{Fore.CYAN}{'='*70}")
    
    # Çekilen dosyaları kontrol et
    raw_data_dir = "/home/io/Development/Projects/RAG/SiteSearchKnowledgeGraphRAG/bursa_baro_kg/data/raw"
    processed_data_dir = "/home/io/Development/Projects/RAG/SiteSearchKnowledgeGraphRAG/bursa_baro_kg/data/processed"
    
    print(f"{Fore.YELLOW}📁 VERİ DİZİNLERİ:")
    
    # Raw data analizi
    try:
        raw_files = os.listdir(raw_data_dir)
        print(f"{Fore.WHITE}   📥 Ham Veri: {Fore.GREEN}{len(raw_files)} dosya")
        
        if raw_files:
            print(f"{Fore.WHITE}   📄 İlk 5 dosya:")
            for i, file in enumerate(raw_files[:5], 1):
                file_path = os.path.join(raw_data_dir, file)
                file_size = os.path.getsize(file_path)
                print(f"{Fore.WHITE}      {i}. {file} ({file_size:,} byte)")
        
    except Exception as e:
        print(f"{Fore.RED}   ❌ Ham veri hatası: {e}")
    
    # Processed data analizi
    try:
        processed_files = os.listdir(processed_data_dir)
        print(f"{Fore.WHITE}   📤 İşlenmiş Veri: {Fore.GREEN}{len(processed_files)} dosya")
        
        if processed_files:
            print(f"{Fore.WHITE}   📄 İlk 5 dosya:")
            for i, file in enumerate(processed_files[:5], 1):
                file_path = os.path.join(processed_data_dir, file)
                file_size = os.path.getsize(file_path)
                print(f"{Fore.WHITE}      {i}. {file} ({file_size:,} byte)")
                
                # JSON dosyasını aç ve içeriğini kontrol et
                if file.endswith('.json'):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            entities = data.get('entities', [])
                            relationships = data.get('relationships', [])
                            print(f"{Fore.WHITE}         📊 {len(entities)} varlık, {len(relationships)} ilişki")
                    except:
                        pass
        
    except Exception as e:
        print(f"{Fore.RED}   ❌ İşlenmiş veri hatası: {e}")
    
    # Neo4j graf analizi
    print(f"\n{Fore.YELLOW}🗄️ NEO4J GRAF ANALİZİ:")
    
    try:
        engine = SemanticSearchEngine()
        
        # Düğüm sayıları
        with engine.driver.session() as session:
            # Toplam düğüm sayısı
            result = session.run("MATCH (n) RETURN count(n) as total_nodes")
            total_nodes = result.single()['total_nodes']
            
            # Düğüm türlerine göre dağılım
            result = session.run("MATCH (n) RETURN labels(n)[0] as label, count(n) as count ORDER BY count DESC")
            node_types = [(record['label'], record['count']) for record in result]
            
            # Toplam ilişki sayısı
            result = session.run("MATCH ()-[r]->() RETURN count(r) as total_relationships")
            total_relationships = result.single()['total_relationships']
            
            # İlişki türlerine göre dağılım
            result = session.run("MATCH ()-[r]->() RETURN type(r) as rel_type, count(r) as count ORDER BY count DESC LIMIT 10")
            relationship_types = [(record['rel_type'], record['count']) for record in result]
            
            # Doküman sayısı
            result = session.run("MATCH (d:Document) RETURN count(d) as doc_count")
            doc_count = result.single()['doc_count']
            
            print(f"{Fore.WHITE}   📊 Toplam Düğüm: {Fore.GREEN}{total_nodes:,}")
            print(f"{Fore.WHITE}   🔗 Toplam İlişki: {Fore.GREEN}{total_relationships:,}")
            print(f"{Fore.WHITE}   📄 Doküman Sayısı: {Fore.GREEN}{doc_count}")
            
            print(f"\n{Fore.YELLOW}   📋 Düğüm Türleri:")
            for label, count in node_types:
                emoji = {
                    'Person': '👤',
                    'Organization': '🏢',
                    'Location': '📍',
                    'Date': '📅',
                    'Document': '📄',
                    'Entity': '🔹',
                    'LegalTerm': '⚖️'
                }.get(label, '🔸')
                print(f"{Fore.WHITE}      {emoji} {label}: {Fore.GREEN}{count:,}")
            
            print(f"\n{Fore.YELLOW}   🔗 En Sık İlişki Türleri:")
            for rel_type, count in relationship_types:
                emoji = {
                    'MENTIONED_WITH': '💬',
                    'BAŞKANIDIR': '👑',
                    'ÜYESİDİR': '👥',
                    'KATILDI': '🤝',
                    'CONTAINS': '📦'
                }.get(rel_type, '🔗')
                print(f"{Fore.WHITE}      {emoji} {rel_type}: {Fore.GREEN}{count:,}")
        
        engine.close()
        
    except Exception as e:
        print(f"{Fore.RED}   ❌ Graf analizi hatası: {e}")
    
    # Veri kalitesi analizi
    print(f"\n{Fore.YELLOW}🎯 VERİ KALİTESİ ANALİZİ:")
    
    try:
        engine = SemanticSearchEngine()
        
        with engine.driver.session() as session:
            # En çok bağlantısı olan kişiler
            result = session.run("""
                MATCH (p:Person)-[r]-()
                RETURN p.name as person, count(r) as connections
                ORDER BY connections DESC
                LIMIT 5
            """)
            top_connected = [(record['person'], record['connections']) for record in result]
            
            # En çok bağlantısı olan kurumlar
            result = session.run("""
                MATCH (o:Organization)-[r]-()
                RETURN o.name as org, count(r) as connections
                ORDER BY connections DESC
                LIMIT 5
            """)
            top_orgs = [(record['org'], record['connections']) for record in result]
            
            print(f"{Fore.WHITE}   👤 En Bağlantılı Kişiler:")
            for person, connections in top_connected:
                print(f"{Fore.WHITE}      • {Fore.CYAN}{person}: {Fore.GREEN}{connections} bağlantı")
            
            print(f"\n{Fore.WHITE}   🏢 En Bağlantılı Kurumlar:")
            for org, connections in top_orgs:
                print(f"{Fore.WHITE}      • {Fore.CYAN}{org}: {Fore.GREEN}{connections} bağlantı")
        
        engine.close()
        
    except Exception as e:
        print(f"{Fore.RED}   ❌ Kalite analizi hatası: {e}")
    
    # Önceki terminal çıktısından bilgiler
    print(f"\n{Fore.YELLOW}📈 ÖNCEDEN BİLİNEN İSTATİSTİKLER:")
    print(f"{Fore.WHITE}   🌐 Bulunan URL: {Fore.GREEN}165")
    print(f"{Fore.WHITE}   📄 Kazınan sayfa: {Fore.GREEN}45")
    print(f"{Fore.WHITE}   ⚙️ İşlenen dosya: {Fore.GREEN}45")
    print(f"{Fore.WHITE}   📊 Graf'a eklenen: {Fore.GREEN}45")
    
    print(f"\n{Fore.GREEN}💡 SONUÇ:")
    print(f"{Fore.WHITE}   • Bursa Barosu sitesinden {Fore.CYAN}165 URL{Fore.WHITE} bulundu")
    print(f"{Fore.WHITE}   • Bunlardan {Fore.CYAN}45 sayfa{Fore.WHITE} başarıyla kazındı (%27)")
    print(f"{Fore.WHITE}   • Her sayfa ortalama {Fore.CYAN}~18 varlık{Fore.WHITE} üretmiş (823/45)")
    print(f"{Fore.WHITE}   • Fuzzy matching ile benzer varlıklar birleştirilmiş")
    print(f"{Fore.WHITE}   • Toplam {Fore.CYAN}2414 ilişki{Fore.WHITE} kurulmuş")

if __name__ == "__main__":
    try:
        analyze_crawling_results()
        print(f"\n{Fore.GREEN}✅ Analiz tamamlandı!")
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Analiz hatası: {e}")
        import traceback
        traceback.print_exc()

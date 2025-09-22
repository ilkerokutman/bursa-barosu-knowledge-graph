#!/usr/bin/env python3
"""
Graf Arama Testi
Gerçek veriler ile arama fonksiyonalitesini test eder
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.search.engine import SemanticSearchEngine
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

def test_search():
    """Arama fonksiyonalitesini test et"""
    
    print(f"{Fore.CYAN}{'='*70}")
    print(f"{Fore.CYAN}🔍 BURSA BAROSU BİLGİ GRAFI ARAMA TESTİ")
    print(f"{Fore.CYAN}{'='*70}")
    
    # Arama motorunu başlat
    try:
        engine = SemanticSearchEngine()
        print(f"{Fore.GREEN}✅ Arama motoru başlatıldı")
    except Exception as e:
        print(f"{Fore.RED}❌ Arama motoru başlatılamadı: {e}")
        return
    
    # Test sorguları
    test_queries = [
        "ayşe kaya",
        "bursa barosu başkanı", 
        "metin öztosun",
        "avukat",
        "başkan",
        "türkiye barolar birliği"
    ]
    
    for query in test_queries:
        print(f"\n{Fore.YELLOW}🔍 Arama: '{query}'")
        print("-" * 50)
        
        try:
            # Varlık arama
            entities = engine.search_entities(query, limit=5)
            
            if entities:
                print(f"{Fore.GREEN}📋 Bulunan Varlıklar ({len(entities)}):")
                for i, entity in enumerate(entities, 1):
                    print(f"{Fore.WHITE}   {i}. {Fore.CYAN}{entity['name']} {Fore.YELLOW}({entity['type']})")
                    if 'score' in entity:
                        print(f"{Fore.WHITE}      📊 Skor: {entity['score']:.2f}")
            else:
                print(f"{Fore.RED}❌ Varlık bulunamadı")
            
            # İlişki arama
            relationships = engine.search_relationships(query, limit=3)
            
            if relationships:
                print(f"\n{Fore.GREEN}🔗 Bulunan İlişkiler ({len(relationships)}):")
                for i, rel in enumerate(relationships, 1):
                    print(f"{Fore.WHITE}   {i}. {Fore.CYAN}{rel['entity1']} {Fore.RED}--[{rel['relation_type']}]--> {Fore.CYAN}{rel['entity2']}")
                    if 'confidence' in rel:
                        print(f"{Fore.WHITE}      📊 Güven: {rel['confidence']}")
            else:
                print(f"{Fore.YELLOW}ℹ️  İlişki bulunamadı")
                
        except Exception as e:
            print(f"{Fore.RED}❌ Arama hatası: {e}")
    
    # Graf istatistikleri
    try:
        print(f"\n{Fore.CYAN}📊 GRAF İSTATİSTİKLERİ:")
        print("-" * 50)
        
        stats = engine.get_graph_statistics()
        
        print(f"{Fore.WHITE}Toplam Düğüm: {Fore.GREEN}{stats.get('total_nodes', 'N/A')}")
        print(f"{Fore.WHITE}Toplam İlişki: {Fore.GREEN}{stats.get('total_relationships', 'N/A')}")
        
        if 'node_types' in stats:
            print(f"\n{Fore.YELLOW}Düğüm Türleri:")
            for node_type, count in stats['node_types'].items():
                emoji = {
                    'Person': '👤',
                    'Organization': '🏢',
                    'Location': '📍',
                    'Date': '📅',
                    'Document': '📄',
                    'LegalTerm': '⚖️'
                }.get(node_type, '🔹')
                print(f"{Fore.WHITE}   {emoji} {node_type}: {Fore.GREEN}{count}")
        
    except Exception as e:
        print(f"{Fore.RED}❌ İstatistik hatası: {e}")
    
    # Bağlantıyı kapat
    try:
        engine.close()
        print(f"\n{Fore.GREEN}✅ Arama motoru kapatıldı")
    except:
        pass

if __name__ == "__main__":
    test_search()

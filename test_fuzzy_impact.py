#!/usr/bin/env python3
"""
Fuzzy Matching Etkisi Test Scripti
Fuzzy matching'in düğüm ve kenar sayısına etkisini gösterir
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.nlp.processor import NLPProcessor
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

def test_fuzzy_impact():
    """Fuzzy matching'in etkisini test et"""
    
    print(f"{Fore.CYAN}{'='*70}")
    print(f"{Fore.CYAN}📊 FUZZY MATCHING ETKİSİ ANALİZİ")
    print(f"{Fore.CYAN}{'='*70}")
    
    # Benzer isimler içeren gerçekçi test metni
    test_text = """
    Bursa Barosu Başkanı Av. Gürkan Altun, 25 Mart 2024 tarihinde Ankara'da 
    düzenlenen Türkiye Barolar Birliği Olağan Genel Kurulu'na katıldı. 
    Toplantıda BURSA BAROSU temsilcileri de hazır bulundu.
    
    Av. Ayşe Kaya, Bursa Barosu üyesi olarak faaliyet göstermektedir. 
    Ayse Kaya aynı zamanda Uludağ Üniversitesi Hukuk Fakültesi mezunudur.
    ULUDAĞ ÜNİVERSİTESİ ile Uludag Universitesi arasında işbirliği protokolü imzalandı.
    
    Prof. Dr. Mehmet Özkan ile Prof Dr Mehmet Ozkan birlikte çalışma yürütmektedir.
    İstanbul Üniversitesi ve Istanbul Universitesi temsilcileri toplantıya katıldı.
    
    Bursa Adliyesi Başsavcısı Mehmet Demir, MEHMET DEMİR olarak da bilinir.
    Türkiye Barolar Birliği ile Turkiye Barolar Birligi aynı kurumdur.
    """
    
    print(f"{Fore.YELLOW}📄 Test Metni Özeti:")
    print(f"{Fore.WHITE}   • Benzer isimler: Türkçe karakter farklılıkları")
    print(f"{Fore.WHITE}   • Büyük/küçük harf varyasyonları")
    print(f"{Fore.WHITE}   • Noktalama işareti farklılıkları")
    print(f"{Fore.WHITE}   • Kısaltma ve tam isim varyasyonları")
    
    # NLP Processor'ı başlat
    processor = NLPProcessor()
    
    print(f"\n{Fore.GREEN}🔄 Metin işleniyor...")
    result = processor.process_text(test_text)
    
    # Sonuçları analiz et
    entities = result['entities']
    relationships = result['relationships']
    merge_log = result.get('fuzzy_merge_log', [])
    
    print(f"\n{Fore.GREEN}📊 SONUÇLAR:")
    print(f"{Fore.WHITE}   • Toplam Düğüm (Varlık): {Fore.CYAN}{len(entities)}")
    print(f"{Fore.WHITE}   • Toplam Kenar (İlişki): {Fore.CYAN}{len(relationships)}")
    print(f"{Fore.WHITE}   • Fuzzy Birleştirme: {Fore.CYAN}{len(merge_log)} grup")
    
    # Varlık türlerine göre dağılım
    entity_types = {}
    for entity in entities:
        entity_type = entity['label']
        entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
    
    print(f"\n{Fore.YELLOW}📋 Düğüm Türleri:")
    for entity_type, count in sorted(entity_types.items()):
        emoji = {
            'PERSON': '👤',
            'ORGANIZATION': '🏢',
            'LOCATION': '📍',
            'DATE': '📅',
            'LEGAL_TERM': '⚖️'
        }.get(entity_type, '🔹')
        print(f"{Fore.WHITE}   {emoji} {entity_type}: {Fore.GREEN}{count}")
    
    # İlişki türlerine göre dağılım
    relation_types = {}
    for rel in relationships:
        rel_type = rel['relation_type']
        relation_types[rel_type] = relation_types.get(rel_type, 0) + 1
    
    print(f"\n{Fore.YELLOW}🔗 Kenar Türleri:")
    for rel_type, count in sorted(relation_types.items()):
        emoji = {
            'BAŞKANIDIR': '👑',
            'ÜYESİDİR': '👥',
            'KATILDI': '🤝',
            'MEZUNU': '🎓',
            'DÜZENLEDİ': '📅',
            'MENTIONED_WITH': '💬'
        }.get(rel_type, '🔗')
        print(f"{Fore.WHITE}   {emoji} {rel_type}: {Fore.GREEN}{count}")
    
    # Fuzzy matching detayları
    if merge_log:
        print(f"\n{Fore.GREEN}🔄 FUZZY MATCHİNG DETAYLARI:")
        total_merged = 0
        for i, merge in enumerate(merge_log, 1):
            merged_count = len(merge['merged'])
            total_merged += merged_count
            print(f"{Fore.WHITE}   {i}. '{Fore.CYAN}{merge['primary']}{Fore.WHITE}' ← {Fore.YELLOW}{merge['merged']} {Fore.MAGENTA}({merge['type']})")
        
        print(f"\n{Fore.GREEN}📈 FUZZY MATCHİNG ETKİSİ:")
        original_entity_count = len(entities) + total_merged
        print(f"{Fore.WHITE}   • Orijinal varlık sayısı: {Fore.RED}{original_entity_count}")
        print(f"{Fore.WHITE}   • Birleştirilen varlık sayısı: {Fore.YELLOW}{total_merged}")
        print(f"{Fore.WHITE}   • Final varlık sayısı: {Fore.GREEN}{len(entities)}")
        print(f"{Fore.WHITE}   • Azalma oranı: {Fore.CYAN}{(total_merged/original_entity_count)*100:.1f}%")
    else:
        print(f"\n{Fore.YELLOW}ℹ️  Fuzzy matching: Birleştirme yapılmadı")
    
    # Güven skoru analizi
    confidence_distribution = {'high': 0, 'medium': 0, 'low': 0}
    for rel in relationships:
        confidence = rel.get('confidence', 0.5)
        if confidence >= 0.8:
            confidence_distribution['high'] += 1
        elif confidence >= 0.6:
            confidence_distribution['medium'] += 1
        else:
            confidence_distribution['low'] += 1
    
    print(f"\n{Fore.YELLOW}📊 İlişki Kalitesi (Güven Skoru):")
    print(f"{Fore.WHITE}   🟢 Yüksek (≥0.8): {Fore.GREEN}{confidence_distribution['high']}")
    print(f"{Fore.WHITE}   🟡 Orta (0.6-0.8): {Fore.YELLOW}{confidence_distribution['medium']}")
    print(f"{Fore.WHITE}   🔴 Düşük (<0.6): {Fore.RED}{confidence_distribution['low']}")
    
    # Örnekler
    print(f"\n{Fore.CYAN}🔍 ÖRNEK DÜĞÜMLER:")
    for i, entity in enumerate(entities[:5], 1):
        print(f"{Fore.WHITE}   {i}. {Fore.CYAN}{entity['text']} {Fore.YELLOW}({entity['label']})")
    
    print(f"\n{Fore.CYAN}🔍 ÖRNEK KENARLAR:")
    high_confidence_rels = [r for r in relationships if r.get('confidence', 0) >= 0.8][:3]
    for i, rel in enumerate(high_confidence_rels, 1):
        confidence = rel.get('confidence', 'N/A')
        method = rel.get('extraction_method', 'N/A')
        print(f"{Fore.WHITE}   {i}. {Fore.CYAN}{rel['entity1']} {Fore.RED}--[{rel['relation_type']}]--> {Fore.CYAN}{rel['entity2']}")
        print(f"{Fore.WHITE}      📊 Güven: {Fore.GREEN}{confidence}, Yöntem: {Fore.MAGENTA}{method}")

if __name__ == "__main__":
    try:
        test_fuzzy_impact()
        print(f"\n{Fore.GREEN}✅ Analiz tamamlandı!")
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Hata: {e}")
        import traceback
        traceback.print_exc()

#!/usr/bin/env python3
"""
Fuzzy Matching Test Script
Tests the new fuzzy entity matching functionality
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.nlp.fuzzy_matcher import TurkishFuzzyMatcher
from bursa_baro_kg.nlp.processor import NLPProcessor
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

def test_fuzzy_similarity():
    """Fuzzy benzerlik testleri"""
    print(f"{Fore.GREEN}🔍 FUZZY BENZERLİK TESTLERİ")
    print("-" * 50)
    
    matcher = TurkishFuzzyMatcher(similarity_threshold=85.0)
    
    # Test çiftleri
    test_pairs = [
        ("Ahmet Yılmaz", "Ahmet Yilmaz"),  # Türkçe karakter farkı
        ("Bursa Barosu", "BURSA BAROSU"),  # Büyük/küçük harf farkı
        ("Prof. Dr. Mehmet Özkan", "Prof Dr Mehmet Ozkan"),  # Noktalama ve Türkçe karakter
        ("Türkiye Barolar Birliği", "Turkiye Barolar Birligi"),  # Türkçe karakterler
        ("Uludağ Üniversitesi", "Uludag Universitesi"),  # Türkçe karakterler
        ("Av. Ayşe Kaya", "Avukat Ayse Kaya"),  # Kısaltma farkı
        ("İstanbul Üniversitesi", "Istanbul Universitesi"),  # İ/I farkı
        ("Completely Different", "Tamamen Farklı"),  # Farklı metinler
    ]
    
    for text1, text2 in test_pairs:
        similarity = matcher.calculate_similarity(text1, text2)
        
        if similarity >= matcher.similarity_threshold:
            color = Fore.GREEN
            status = "✅ MATCH"
        elif similarity >= 70:
            color = Fore.YELLOW
            status = "⚠️  PARTIAL"
        else:
            color = Fore.RED
            status = "❌ NO MATCH"
        
        print(f"{color}{status} {similarity:5.1f}% - '{text1}' vs '{text2}'")

def test_entity_merging():
    """Varlık birleştirme testleri"""
    print(f"\n{Fore.GREEN}🔗 VARLIK BİRLEŞTİRME TESTLERİ")
    print("-" * 50)
    
    # Test varlıkları (benzer isimler içeren)
    test_entities = [
        {'text': 'Ahmet Yılmaz', 'label': 'PERSON'},
        {'text': 'Ahmet Yilmaz', 'label': 'PERSON'},  # Türkçe karakter farkı
        {'text': 'AHMET YILMAZ', 'label': 'PERSON'},  # Büyük harf farkı
        {'text': 'Bursa Barosu', 'label': 'ORGANIZATION'},
        {'text': 'BURSA BAROSU', 'label': 'ORGANIZATION'},  # Büyük harf farkı
        {'text': 'Prof. Dr. Mehmet Özkan', 'label': 'PERSON'},
        {'text': 'Prof Dr Mehmet Ozkan', 'label': 'PERSON'},  # Noktalama ve karakter farkı
        {'text': 'Ayşe Demir', 'label': 'PERSON'},  # Benzersiz varlık
        {'text': 'İstanbul', 'label': 'LOCATION'},
        {'text': 'Istanbul', 'label': 'LOCATION'},  # İ/I farkı
    ]
    
    matcher = TurkishFuzzyMatcher(similarity_threshold=85.0)
    
    print(f"{Fore.YELLOW}Orijinal varlıklar ({len(test_entities)}):")
    for i, entity in enumerate(test_entities, 1):
        print(f"   {i}. {entity['text']} ({entity['label']})")
    
    # Birleştirme işlemi
    merged_entities, merge_log = matcher.merge_similar_entities(test_entities)
    
    print(f"\n{Fore.GREEN}Birleştirilmiş varlıklar ({len(merged_entities)}):")
    for i, entity in enumerate(merged_entities, 1):
        print(f"   {i}. {entity['text']} ({entity['label']})")
    
    if merge_log:
        print(f"\n{Fore.CYAN}Birleştirme detayları:")
        for merge in merge_log:
            print(f"   🔗 '{merge['primary']}' <- {merge['merged']} ({merge['type']})")
    else:
        print(f"\n{Fore.YELLOW}Hiç birleştirme yapılmadı.")

def test_full_nlp_with_fuzzy():
    """Tam NLP pipeline'ı fuzzy matching ile test et"""
    print(f"\n{Fore.GREEN}🧠 TAM NLP PİPELİNE + FUZZY MATCHİNG TESTİ")
    print("-" * 50)
    
    # Benzer isimler içeren test metni
    test_text = """
    Bursa Barosu Başkanı Ahmet Yılmaz ile BURSA BAROSU üyesi Ahmet Yilmaz 
    arasında toplantı düzenlendi. Toplantıya Prof. Dr. Mehmet Özkan ve 
    Prof Dr Mehmet Ozkan da katıldı. İstanbul'dan gelen delegasyon ile 
    Istanbul Üniversitesi temsilcileri de hazır bulundu.
    """
    
    processor = NLPProcessor()
    result = processor.process_text(test_text)
    
    print(f"{Fore.WHITE}Test metni:")
    print(f"{Fore.CYAN}{test_text.strip()}")
    
    print(f"\n{Fore.YELLOW}Bulunan varlıklar ({len(result['entities'])}):")
    for i, entity in enumerate(result['entities'], 1):
        print(f"   {i}. {entity['text']} ({entity['label']})")
    
    print(f"\n{Fore.YELLOW}Bulunan ilişkiler ({len(result['relationships'])}):")
    for i, rel in enumerate(result['relationships'], 1):
        confidence = rel.get('confidence', 'N/A')
        method = rel.get('extraction_method', 'N/A')
        print(f"   {i}. {rel['entity1']} --[{rel['relation_type']}]--> {rel['entity2']}")
        print(f"      📊 Güven: {confidence}, Yöntem: {method}")
    
    # Fuzzy matching sonuçları
    if result.get('fuzzy_merge_log'):
        print(f"\n{Fore.GREEN}Fuzzy matching sonuçları:")
        for merge in result['fuzzy_merge_log']:
            print(f"   🔗 '{merge['primary']}' <- {merge['merged']} ({merge['type']})")
    else:
        print(f"\n{Fore.YELLOW}Fuzzy matching: Birleştirme yapılmadı")

def test_performance():
    """Performans testi"""
    print(f"\n{Fore.GREEN}⚡ PERFORMANS TESTİ")
    print("-" * 50)
    
    import time
    
    # Büyük varlık listesi oluştur
    large_entity_list = []
    base_names = ["Ahmet Yılmaz", "Bursa Barosu", "Prof. Dr. Mehmet Özkan", "İstanbul Üniversitesi"]
    
    for base_name in base_names:
        # Her isim için varyasyonlar oluştur
        variations = [
            base_name,
            base_name.upper(),
            base_name.lower(),
            base_name.replace('ı', 'i').replace('ğ', 'g').replace('ü', 'u').replace('ş', 's').replace('ç', 'c').replace('ö', 'o'),
            base_name.replace('.', '').replace(',', ''),
        ]
        
        for variation in variations:
            large_entity_list.append({
                'text': variation,
                'label': 'PERSON' if 'Prof' in variation or 'Ahmet' in variation else 'ORGANIZATION'
            })
    
    print(f"Test varlık sayısı: {len(large_entity_list)}")
    
    matcher = TurkishFuzzyMatcher(similarity_threshold=85.0)
    
    start_time = time.time()
    merged_entities, merge_log = matcher.merge_similar_entities(large_entity_list)
    end_time = time.time()
    
    processing_time = end_time - start_time
    
    print(f"İşlem süresi: {processing_time:.3f} saniye")
    print(f"Orijinal varlık: {len(large_entity_list)}")
    print(f"Birleştirilmiş varlık: {len(merged_entities)}")
    print(f"Birleştirilen grup: {len(merge_log)}")
    print(f"Varlık başına süre: {processing_time/len(large_entity_list)*1000:.2f} ms")

if __name__ == "__main__":
    try:
        print(f"{Fore.CYAN}{'='*60}")
        print(f"{Fore.CYAN}🔍 FUZZY MATCHİNG TEST SÜİTİ")
        print(f"{Fore.CYAN}{'='*60}")
        
        test_fuzzy_similarity()
        test_entity_merging()
        test_full_nlp_with_fuzzy()
        test_performance()
        
        print(f"\n{Fore.GREEN}✅ Tüm testler tamamlandı!")
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Test hatası: {e}")
        import traceback
        traceback.print_exc()

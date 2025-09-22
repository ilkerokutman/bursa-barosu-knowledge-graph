#!/usr/bin/env python3
"""
Türkçe İlişki Çıkarım Testi
Yeni kural tabanlı ilişki çıkarım sistemini test eder.
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.nlp.processor import NLPProcessor
from bursa_baro_kg.nlp.relationship_extractor import TurkishRelationshipExtractor

def test_relationship_extraction():
    """İlişki çıkarım testlerini çalıştır"""
    
    print("🧪 Türkçe İlişki Çıkarım Testi Başlatılıyor...")
    print("=" * 60)
    
    # Test metinleri
    test_texts = [
        """
        Bursa Barosu Başkanı Ahmet Yılmaz, 15 Ocak 2024 tarihinde İstanbul'da düzenlenen 
        Türkiye Barolar Birliği toplantısına katıldı. Toplantıda Adalet Bakanlığı temsilcileri 
        de hazır bulundu. Bursa Üniversitesi Hukuk Fakültesi Dekanı Prof. Dr. Mehmet Özkan 
        da konuşma yaptı.
        """,
        """
        Avukat Ayşe Demir, Bursa Barosu üyesi olarak faaliyet göstermektedir. 
        Kendisi aynı zamanda Uludağ Üniversitesi mezunudur. Bursa Adliyesi'nde 
        çalışan Müdür Yardımcısı Hasan Kaya ile birlikte çeşitli projelerde 
        işbirliği yapmaktadır.
        """,
        """
        Ankara'da düzenlenen Hukuk Sempozyumu'na Bursa Barosu tarafından organize 
        edilen delegasyon katıldı. Sempozyumda konuşan Prof. Dr. Zeynep Arslan, 
        İstanbul Üniversitesi Hukuk Fakültesi öğretim üyesidir.
        """
    ]
    
    # NLP Processor'ı başlat
    processor = NLPProcessor()
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n🔍 TEST METNİ {i}:")
        print("-" * 40)
        print(text.strip())
        print("-" * 40)
        
        # Metni işle
        result = processor.process_text(text)
        
        print(f"\n📋 BULUNAN VARLIKLAR ({len(result['entities'])}):")
        for j, entity in enumerate(result['entities'], 1):
            print(f"   {j}. {entity['text']} ({entity['label']})")
        
        print(f"\n🔗 BULUNAN İLİŞKİLER ({len(result['relationships'])}):")
        for j, rel in enumerate(result['relationships'], 1):
            confidence = rel.get('confidence', 'N/A')
            method = rel.get('extraction_method', 'N/A')
            print(f"   {j}. {rel['entity1']} --[{rel['relation_type']}]--> {rel['entity2']}")
            print(f"      📊 Güven: {confidence}, Yöntem: {method}")
        
        print("\n" + "=" * 60)

def test_pattern_statistics():
    """Kalıp istatistiklerini göster"""
    print("\n📊 KALIP İSTATİSTİKLERİ:")
    print("-" * 40)
    
    extractor = TurkishRelationshipExtractor()
    stats = extractor.get_pattern_statistics()
    
    print(f"Toplam Kalıp: {stats['total_patterns']}")
    
    print("\nKalıp Türleri:")
    for pattern_type, count in stats['pattern_types'].items():
        print(f"   • {pattern_type}: {count}")
    
    print("\nGüven Skoru Dağılımı:")
    for conf_range, count in stats['confidence_distribution'].items():
        print(f"   • {conf_range}: {count}")

if __name__ == "__main__":
    try:
        test_relationship_extraction()
        test_pattern_statistics()
        print("\n✅ Test tamamlandı!")
        
    except Exception as e:
        print(f"\n❌ Test hatası: {e}")
        import traceback
        traceback.print_exc()

#!/usr/bin/env python3
"""
Bursa Barosu Bilgi Grafı - Aşama 2 İyileştirmeleri Demo
Kural tabanlı ilişki çıkarımı ve güven skorları gösterimi
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from bursa_baro_kg.nlp.processor import NLPProcessor
from bursa_baro_kg.nlp.relationship_extractor import TurkishRelationshipExtractor
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

def print_header():
    """Demo başlığı"""
    print(f"{Fore.CYAN}{'='*80}")
    print(f"{Fore.CYAN}🏛️  BURSA BAROSU BİLGİ GRAFI - AŞAMA 2 İYİLEŞTİRMELERİ  🏛️")
    print(f"{Fore.CYAN}{'='*80}")
    print(f"{Fore.YELLOW}📋 Yenilikler:")
    print(f"{Fore.WHITE}   • Kural tabanlı ilişki çıkarımı")
    print(f"{Fore.WHITE}   • Spesifik ilişki türleri (BAŞKANIDIR, ÜYESİDİR, KATILDI, vb.)")
    print(f"{Fore.WHITE}   • Güven skorları (0.0-1.0)")
    print(f"{Fore.WHITE}   • Çıkarım yöntemi takibi")
    print(f"{Fore.CYAN}{'='*80}")

def demo_relationship_extraction():
    """İlişki çıkarım demosunu çalıştır"""
    
    print(f"\n{Fore.GREEN}🔍 KURAL TABANLI İLİŞKİ ÇIKARİMİ DEMOSİ")
    print("-" * 60)
    
    # Test metinleri - gerçek Bursa Barosu senaryoları
    demo_texts = [
        {
            "title": "Baro Başkanı ve Toplantı",
            "text": """
            Bursa Barosu Başkanı Av. Gürkan Altun, 25 Mart 2024 tarihinde Ankara'da 
            düzenlenen Türkiye Barolar Birliği Olağan Genel Kurulu'na katıldı. 
            Toplantıda hukuk reformları ve avukat hakları konuları ele alındı.
            """
        },
        {
            "title": "Üyelik ve Eğitim",
            "text": """
            Av. Ayşe Kaya, Bursa Barosu üyesi olarak faaliyet göstermektedir. 
            Kendisi Uludağ Üniversitesi Hukuk Fakültesi mezunudur ve aile hukuku 
            alanında uzmanlaşmıştır.
            """
        },
        {
            "title": "Kurum İşbirlikleri",
            "text": """
            Bursa Adliyesi Başsavcısı Mehmet Demir ile Bursa Barosu arasında 
            hukuki süreçlerin iyileştirilmesi konusunda işbirliği protokolü imzalandı. 
            Protokol, Bursa Üniversitesi Rektörü Prof. Dr. Ahmet Saim Kılavuz 
            tarafından da desteklendi.
            """
        }
    ]
    
    # NLP Processor'ı başlat
    processor = NLPProcessor()
    
    for i, demo in enumerate(demo_texts, 1):
        print(f"\n{Fore.BLUE}📄 DEMO {i}: {demo['title']}")
        print("-" * 40)
        print(f"{Fore.WHITE}{demo['text'].strip()}")
        print("-" * 40)
        
        # Metni işle
        result = processor.process_text(demo['text'])
        
        print(f"\n{Fore.GREEN}📋 BULUNAN VARLIKLAR ({len(result['entities'])}):")
        for j, entity in enumerate(result['entities'], 1):
            print(f"{Fore.WHITE}   {j}. {Fore.CYAN}{entity['text']} {Fore.YELLOW}({entity['label']})")
        
        print(f"\n{Fore.GREEN}🔗 BULUNAN İLİŞKİLER ({len(result['relationships'])}):")
        
        # İlişkileri güven skoruna göre sırala
        sorted_rels = sorted(result['relationships'], key=lambda x: x.get('confidence', 0), reverse=True)
        
        for j, rel in enumerate(sorted_rels, 1):
            confidence = rel.get('confidence', 'N/A')
            method = rel.get('extraction_method', 'N/A')
            
            # Güven skoruna göre renklendirme
            if isinstance(confidence, float):
                if confidence >= 0.8:
                    conf_color = Fore.GREEN
                elif confidence >= 0.6:
                    conf_color = Fore.YELLOW
                else:
                    conf_color = Fore.RED
            else:
                conf_color = Fore.WHITE
            
            # İlişki türüne göre emoji
            rel_emoji = {
                'BAŞKANIDIR': '👑',
                'ÜYESİDİR': '👥',
                'KATILDI': '🤝',
                'MEZUNU': '🎓',
                'DÜZENLEDİ': '📅',
                'MENTIONED_WITH': '💬'
            }.get(rel['relation_type'], '🔗')
            
            print(f"{Fore.WHITE}   {j}. {Fore.CYAN}{rel['entity1']} {rel_emoji} {Fore.RED}[{rel['relation_type']}]{rel_emoji} {Fore.CYAN}{rel['entity2']}")
            print(f"{Fore.WHITE}      📊 Güven: {conf_color}{confidence}{Fore.WHITE}, Yöntem: {Fore.MAGENTA}{method}")
        
        print(f"\n{Fore.CYAN}{'-'*60}")

def demo_pattern_statistics():
    """Kalıp istatistikleri demosunu göster"""
    print(f"\n{Fore.GREEN}📊 KALIP İSTATİSTİKLERİ")
    print("-" * 60)
    
    extractor = TurkishRelationshipExtractor()
    stats = extractor.get_pattern_statistics()
    
    print(f"{Fore.WHITE}Toplam Kalıp Sayısı: {Fore.GREEN}{stats['total_patterns']}")
    
    print(f"\n{Fore.YELLOW}📋 Kalıp Türleri:")
    for pattern_type, count in sorted(stats['pattern_types'].items()):
        emoji = {
            'BAŞKANIDIR': '👑',
            'ÜYESİDİR': '👥',
            'KATILDI': '🤝',
            'MEZUNU': '🎓',
            'DÜZENLEDİ': '📅',
            'MÜDÜRÜDİR': '💼',
            'AVUKATIDIR': '⚖️',
            'BULUNUR': '📍'
        }.get(pattern_type, '🔗')
        print(f"{Fore.WHITE}   {emoji} {pattern_type}: {Fore.GREEN}{count}")
    
    print(f"\n{Fore.YELLOW}📈 Güven Skoru Dağılımı:")
    for conf_range, count in sorted(stats['confidence_distribution'].items()):
        print(f"{Fore.WHITE}   📊 {conf_range}: {Fore.GREEN}{count} kalıp")

def demo_comparison():
    """Eski vs yeni sistem karşılaştırması"""
    print(f"\n{Fore.GREEN}⚖️  ESKİ vs YENİ SİSTEM KARŞILAŞTIRMASI")
    print("-" * 60)
    
    print(f"{Fore.RED}❌ Eski Sistem (Aşama 1):")
    print(f"{Fore.WHITE}   • Sadece MENTIONED_WITH ilişkisi")
    print(f"{Fore.WHITE}   • Güven skoru yok")
    print(f"{Fore.WHITE}   • Basit birlikte geçme mantığı")
    print(f"{Fore.WHITE}   • Çıkarım yöntemi takibi yok")
    
    print(f"\n{Fore.GREEN}✅ Yeni Sistem (Aşama 2):")
    print(f"{Fore.WHITE}   • 8+ spesifik ilişki türü")
    print(f"{Fore.WHITE}   • 0.0-1.0 güven skorları")
    print(f"{Fore.WHITE}   • Kural tabanlı akıllı çıkarım")
    print(f"{Fore.WHITE}   • Çıkarım yöntemi takibi")
    print(f"{Fore.WHITE}   • Türkçe dil yapısına uygun kalıplar")
    
    print(f"\n{Fore.YELLOW}📈 Kalite İyileştirmeleri:")
    print(f"{Fore.WHITE}   • %90+ güven skorlu ilişkiler")
    print(f"{Fore.WHITE}   • Daha az gürültü (false positive)")
    print(f"{Fore.WHITE}   • Anlamsal olarak zengin graf")

if __name__ == "__main__":
    try:
        print_header()
        demo_relationship_extraction()
        demo_pattern_statistics()
        demo_comparison()
        
        print(f"\n{Fore.GREEN}✅ Demo tamamlandı!")
        print(f"{Fore.YELLOW}💡 Sonraki adımlar:")
        print(f"{Fore.WHITE}   • Aşama 3: Performans optimizasyonu")
        print(f"{Fore.WHITE}   • Fuzzy eşleştirme")
        print(f"{Fore.WHITE}   • Kullanıcı geri bildirimi")
        
    except Exception as e:
        print(f"\n{Fore.RED}❌ Demo hatası: {e}")
        import traceback
        traceback.print_exc()

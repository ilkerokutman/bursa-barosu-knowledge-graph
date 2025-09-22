"""
Bursa Barosu İlişki Çıkarım Modülü
Türkçe dil yapısına uygun kural tabanlı ilişki çıkarımı yapar.
"""
import re
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

# Logging ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class RelationshipPattern:
    """İlişki kalıbı veri sınıfı"""
    pattern: re.Pattern
    relation_type: str
    entity1_group: int  # regex grubunda entity1'in pozisyonu
    entity2_group: int  # regex grubunda entity2'in pozisyonu
    confidence: float   # bu kalıbın güven skoru (0.0-1.0)
    description: str    # kalıbın açıklaması


class TurkishRelationshipExtractor:
    """Türkçe metinler için kural tabanlı ilişki çıkarımı"""
    
    def __init__(self):
        """İlişki çıkarım motorunu başlat"""
        self.patterns = self._initialize_patterns()
        logger.info(f"Türkçe ilişki çıkarım motoru başlatıldı. {len(self.patterns)} kalıp yüklendi.")
    
    def _initialize_patterns(self) -> List[RelationshipPattern]:
        """Türkçe dil yapısına uygun ilişki kalıplarını başlat"""
        patterns = []
        
        # 1. Başkanlık/Yöneticilik İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)\s+(?:Başkanı|başkanı)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+){1,3})', re.IGNORECASE),
                relation_type='BAŞKANIDIR',
                entity1_group=2,  # kişi
                entity2_group=1,  # kurum
                confidence=0.95,
                description='X Başkanı Y -> Y, X\'in başkanıdır'
            ),
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+){1,3}),?\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)\s+(?:Başkanı|başkanı)', re.IGNORECASE),
                relation_type='BAŞKANIDIR',
                entity1_group=1,  # kişi
                entity2_group=2,  # kurum
                confidence=0.90,
                description='X, Y Başkanı -> X, Y\'nin başkanıdır'
            ),
        ])
        
        # 2. Üyelik İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+){1,3}),?\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)\s+(?:üyesi|Üyesi)(?:\s+olarak)?', re.IGNORECASE),
                relation_type='ÜYESİDİR',
                entity1_group=1,  # kişi
                entity2_group=2,  # kurum
                confidence=0.90,
                description='X, Y üyesi -> X, Y\'nin üyesidir'
            ),
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)\s+(?:üyesi|Üyesi)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+){1,3})', re.IGNORECASE),
                relation_type='ÜYESİDİR',
                entity1_group=2,  # kişi
                entity2_group=1,  # kurum
                confidence=0.85,
                description='X üyesi Y -> Y, X\'in üyesidir'
            ),
        ])
        
        # 3. Katılım İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+){1,4}),?\s+(?:.*?)\s+(?:katıldı|katılmıştır|iştirak\s+etti)', re.IGNORECASE),
                relation_type='KATILDI',
                entity1_group=1,  # kişi/kurum
                entity2_group=0,  # etkinlik (bağlamdan çıkarılacak)
                confidence=0.80,
                description='X ... katıldı -> X katıldı'
            ),
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)\s+(?:tarafından\s+organize\s+edilen|düzenlenen)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)*)', re.IGNORECASE),
                relation_type='DÜZENLEDİ',
                entity1_group=1,  # kurum
                entity2_group=2,  # etkinlik
                confidence=0.90,
                description='X tarafından düzenlenen Y -> X, Y\'yi düzenledi'
            ),
        ])
        
        # 4. Görev/Pozisyon İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:Müdürü|müdürü|Genel\s+Müdürü)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+)', re.IGNORECASE),
                relation_type='MÜDÜRÜDİR',
                entity1_group=2,  # kişi
                entity2_group=1,  # kurum
                confidence=0.90,
                description='X Müdürü Y -> Y, X\'in müdürüdür'
            ),
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:Avukatı|avukatı)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+)', re.IGNORECASE),
                relation_type='AVUKATIDIR',
                entity1_group=2,  # kişi
                entity2_group=1,  # kurum/kişi
                confidence=0.85,
                description='X Avukatı Y -> Y, X\'in avukatıdır'
            ),
        ])
        
        # 5. Eğitim İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:Üniversitesi|üniversitesi)(?:\'?nden?)\s+mezun\s+(?:olan\s+)?([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+)', re.IGNORECASE),
                relation_type='MEZUNU',
                entity1_group=2,  # kişi
                entity2_group=1,  # üniversite
                confidence=0.90,
                description='X Üniversitesi mezunu Y -> Y, X Üniversitesi mezunu'
            ),
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?),?\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:Üniversitesi|üniversitesi)\s+mezunu', re.IGNORECASE),
                relation_type='MEZUNU',
                entity1_group=1,  # kişi
                entity2_group=2,  # üniversite
                confidence=0.85,
                description='X, Y Üniversitesi mezunu'
            ),
        ])
        
        # 6. Coğrafi/Konumsal İlişkiler
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:\'?da|\'?de|\'?ta|\'?te)\s+(?:bulunan|yer\s+alan)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+)', re.IGNORECASE),
                relation_type='BULUNUR',
                entity1_group=2,  # kurum/yer
                entity2_group=1,  # şehir/bölge
                confidence=0.80,
                description='X\'da bulunan Y -> Y, X\'da bulunur'
            ),
        ])
        
        # 7. Organizasyon İlişkileri
        patterns.extend([
            RelationshipPattern(
                pattern=re.compile(r'([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+?)\s+(?:tarafından\s+)?(?:düzenlenen|organize\s+edilen)\s+([A-ZÇĞIÖŞÜ][a-zçğıöşü\s]+)', re.IGNORECASE),
                relation_type='DÜZENLEDİ',
                entity1_group=1,  # kurum
                entity2_group=2,  # etkinlik
                confidence=0.85,
                description='X tarafından düzenlenen Y -> X, Y\'yi düzenledi'
            ),
        ])
        
        return patterns
    
    def extract_relationships(self, text: str, entities: List[Dict]) -> List[Dict]:
        """
        Metinden kural tabanlı ilişkileri çıkarır
        
        Args:
            text (str): İşlenecek metin
            entities (List[Dict]): Metinde bulunan varlıklar
            
        Returns:
            List[Dict]: Çıkarılan ilişkiler
        """
        relationships = []
        
        # Cümlelere böl
        sentences = re.split(r'[.!?]+', text)
        
        for sentence_idx, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if len(sentence) < 10:  # Çok kısa cümleleri atla
                continue
            
            # Her kalıbı dene
            for pattern in self.patterns:
                matches = pattern.pattern.finditer(sentence)
                
                for match in matches:
                    try:
                        # Varlıkları çıkar
                        entity1_text = match.group(pattern.entity1_group).strip() if pattern.entity1_group > 0 else None
                        entity2_text = match.group(pattern.entity2_group).strip() if pattern.entity2_group > 0 else None
                        
                        # Geçerlilik kontrolü
                        if not entity1_text or not entity2_text:
                            continue
                        
                        if len(entity1_text) < 3 or len(entity2_text) < 3:
                            continue
                        
                        # Çok kısa kelimeler veya tek karakterli kelimeler
                        if any(len(word) < 2 for word in entity1_text.split()) or any(len(word) < 2 for word in entity2_text.split()):
                            continue
                        
                        # Sadece sayı veya özel karakter içeren varlıkları filtrele
                        if re.match(r'^[\d\s\W]+$', entity1_text) or re.match(r'^[\d\s\W]+$', entity2_text):
                            continue
                        
                        # Varlık tiplerini belirle (mevcut varlık listesinden)
                        entity1_type = self._get_entity_type(entity1_text, entities)
                        entity2_type = self._get_entity_type(entity2_text, entities)
                        
                        # İlişkiyi oluştur
                        relationship = {
                            'entity1': entity1_text,
                            'entity1_label': entity1_type,
                            'entity2': entity2_text,
                            'entity2_label': entity2_type,
                            'relation_type': pattern.relation_type,
                            'confidence': pattern.confidence,
                            'sentence': sentence,
                            'sentence_idx': sentence_idx,
                            'pattern_description': pattern.description,
                            'extraction_method': 'rule_based'
                        }
                        
                        relationships.append(relationship)
                        
                        logger.debug(f"İlişki bulundu: {entity1_text} --[{pattern.relation_type}]--> {entity2_text}")
                        
                    except Exception as e:
                        logger.warning(f"Kalıp eşleştirme hatası: {e}")
                        continue
        
        # Duplicate temizliği
        unique_relationships = self._remove_duplicates(relationships)
        
        logger.info(f"Kural tabanlı çıkarım: {len(unique_relationships)} ilişki bulundu")
        return unique_relationships
    
    def _get_entity_type(self, entity_text: str, entities: List[Dict]) -> str:
        """Varlık metnine göre tipini belirle"""
        # Önce mevcut varlık listesinde ara
        for entity in entities:
            if entity['text'].lower() == entity_text.lower():
                return entity['label']
        
        # Bulunamazsa heuristik yöntemlerle tahmin et
        entity_lower = entity_text.lower()
        
        # Kişi isimleri (2-3 kelime, büyük harfle başlayan)
        if re.match(r'^[A-ZÇĞIÖŞÜ][a-zçğıöşü]+\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+(?:\s+[A-ZÇĞIÖŞÜ][a-zçğıöşü]+)?$', entity_text):
            return 'PERSON'
        
        # Kurum isimleri
        if any(keyword in entity_lower for keyword in ['baro', 'mahkeme', 'üniversite', 'bakanlık', 'müdürlük', 'dernek', 'vakıf']):
            return 'ORGANIZATION'
        
        # Yer isimleri
        if any(keyword in entity_lower for keyword in ['şehir', 'il', 'mahalle', 'cadde', 'sokak']) or entity_text in ['Bursa', 'İstanbul', 'Ankara']:
            return 'LOCATION'
        
        # Varsayılan
        return 'ENTITY'
    
    def _remove_duplicates(self, relationships: List[Dict]) -> List[Dict]:
        """İlişki listesinden duplikatları kaldır"""
        unique_relationships = []
        seen = set()
        
        for rel in relationships:
            # Anahtar oluştur (büyük/küçük harf duyarsız)
            key = (
                rel['entity1'].lower(),
                rel['entity2'].lower(),
                rel['relation_type']
            )
            
            if key not in seen:
                seen.add(key)
                unique_relationships.append(rel)
        
        return unique_relationships
    
    def get_pattern_statistics(self) -> Dict:
        """Kalıp istatistiklerini döndür"""
        stats = {
            'total_patterns': len(self.patterns),
            'pattern_types': {},
            'confidence_distribution': {}
        }
        
        for pattern in self.patterns:
            # Tip istatistikleri
            if pattern.relation_type not in stats['pattern_types']:
                stats['pattern_types'][pattern.relation_type] = 0
            stats['pattern_types'][pattern.relation_type] += 1
            
            # Güven skoru dağılımı
            conf_range = f"{int(pattern.confidence * 10) * 10}%"
            if conf_range not in stats['confidence_distribution']:
                stats['confidence_distribution'][conf_range] = 0
            stats['confidence_distribution'][conf_range] += 1
        
        return stats

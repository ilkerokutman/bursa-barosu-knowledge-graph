"""
Bursa Barosu Fuzzy Eşleştirme Modülü
Benzer varlık isimlerini birleştirmek için fuzzy matching kullanır.
"""
import logging
from typing import List, Dict, Tuple, Optional
from rapidfuzz import fuzz, process
from dataclasses import dataclass
import re

# Logging ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FuzzyMatch:
    """Fuzzy eşleştirme sonucu"""
    original: str
    matched: str
    score: float
    method: str


class TurkishFuzzyMatcher:
    """Türkçe metinler için fuzzy eşleştirme"""
    
    def __init__(self, similarity_threshold: float = 85.0):
        """
        Fuzzy matcher'ı başlat
        
        Args:
            similarity_threshold (float): Minimum benzerlik skoru (0-100)
        """
        self.similarity_threshold = similarity_threshold
        self.turkish_char_map = {
            'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u',
            'Ç': 'C', 'Ğ': 'G', 'İ': 'I', 'Ö': 'O', 'Ş': 'S', 'Ü': 'U'
        }
        logger.info(f"Fuzzy matcher başlatıldı. Eşik: {similarity_threshold}")
    
    def normalize_for_comparison(self, text: str) -> str:
        """
        Karşılaştırma için metni normalize et
        
        Args:
            text (str): Normalize edilecek metin
            
        Returns:
            str: Normalize edilmiş metin
        """
        # Küçük harfe çevir
        text = text.lower()
        
        # Türkçe karakterleri İngilizce karşılıklarıyla değiştir
        for tr_char, en_char in self.turkish_char_map.items():
            text = text.replace(tr_char.lower(), en_char)
        
        # Fazla boşlukları temizle
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Noktalama işaretlerini kaldır
        text = re.sub(r'[^\w\s]', '', text)
        
        return text
    
    def find_similar_entities(self, entities: List[Dict], entity_type: str = None) -> List[Tuple[Dict, Dict, float]]:
        """
        Benzer varlıkları bul
        
        Args:
            entities (List[Dict]): Varlık listesi
            entity_type (str): Sadece belirli tip varlıkları karşılaştır
            
        Returns:
            List[Tuple[Dict, Dict, float]]: (entity1, entity2, similarity_score) listesi
        """
        similar_pairs = []
        
        # Tip filtresi uygula
        if entity_type:
            filtered_entities = [e for e in entities if e.get('label') == entity_type]
        else:
            filtered_entities = entities
        
        # Her varlığı diğerleriyle karşılaştır
        for i in range(len(filtered_entities)):
            for j in range(i + 1, len(filtered_entities)):
                entity1 = filtered_entities[i]
                entity2 = filtered_entities[j]
                
                # Aynı varlık ise atla
                if entity1['text'] == entity2['text']:
                    continue
                
                # Benzerlik skorunu hesapla
                similarity = self.calculate_similarity(entity1['text'], entity2['text'])
                
                if similarity >= self.similarity_threshold:
                    similar_pairs.append((entity1, entity2, similarity))
        
        # Benzerlik skoruna göre sırala
        similar_pairs.sort(key=lambda x: x[2], reverse=True)
        
        logger.info(f"Benzer varlık çiftleri bulundu: {len(similar_pairs)}")
        return similar_pairs
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        İki metin arasındaki benzerlik skorunu hesapla
        
        Args:
            text1 (str): İlk metin
            text2 (str): İkinci metin
            
        Returns:
            float: Benzerlik skoru (0-100)
        """
        # Metinleri normalize et
        norm1 = self.normalize_for_comparison(text1)
        norm2 = self.normalize_for_comparison(text2)
        
        # Farklı benzerlik metriklerini dene
        scores = []
        
        # 1. Ratio (genel benzerlik)
        scores.append(fuzz.ratio(norm1, norm2))
        
        # 2. Partial ratio (kısmi benzerlik)
        scores.append(fuzz.partial_ratio(norm1, norm2))
        
        # 3. Token sort ratio (kelime sırası önemli değil)
        scores.append(fuzz.token_sort_ratio(norm1, norm2))
        
        # 4. Token set ratio (kelime kümesi benzerliği)
        scores.append(fuzz.token_set_ratio(norm1, norm2))
        
        # En yüksek skoru döndür
        max_score = max(scores)
        
        logger.debug(f"Benzerlik: '{text1}' vs '{text2}' = {max_score}")
        return max_score
    
    def merge_similar_entities(self, entities: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Benzer varlıkları birleştir
        
        Args:
            entities (List[Dict]): Varlık listesi
            
        Returns:
            Tuple[List[Dict], List[Dict]]: (merged_entities, merge_log)
        """
        merged_entities = []
        merge_log = []
        processed_texts = set()
        
        # Varlıkları tipe göre grupla
        entity_groups = {}
        for entity in entities:
            entity_type = entity.get('label', 'UNKNOWN')
            if entity_type not in entity_groups:
                entity_groups[entity_type] = []
            entity_groups[entity_type].append(entity)
        
        # Her tip için ayrı ayrı işle
        for entity_type, type_entities in entity_groups.items():
            logger.info(f"İşleniyor: {entity_type} ({len(type_entities)} varlık)")
            
            # Bu tip için benzer çiftleri bul
            similar_pairs = self.find_similar_entities(type_entities, entity_type)
            
            # Birleştirme grupları oluştur
            merge_groups = self._create_merge_groups(similar_pairs)
            
            # Her grubu birleştir
            for group in merge_groups:
                if len(group) > 1:
                    # Grup içindeki en uzun/en kapsamlı ismi seç
                    primary_entity = self._select_primary_entity(group)
                    merged_entities.append(primary_entity)
                    
                    # Birleştirme logunu kaydet
                    merged_names = [e['text'] for e in group if e['text'] != primary_entity['text']]
                    if merged_names:
                        merge_log.append({
                            'primary': primary_entity['text'],
                            'merged': merged_names,
                            'type': entity_type,
                            'count': len(group)
                        })
                    
                    # İşlenmiş olarak işaretle
                    for entity in group:
                        processed_texts.add(entity['text'])
                else:
                    # Tek varlık, doğrudan ekle
                    merged_entities.append(group[0])
                    processed_texts.add(group[0]['text'])
            
            # İşlenmemiş varlıkları ekle
            for entity in type_entities:
                if entity['text'] not in processed_texts:
                    merged_entities.append(entity)
        
        logger.info(f"Birleştirme tamamlandı: {len(entities)} -> {len(merged_entities)} varlık")
        logger.info(f"Birleştirilen grup sayısı: {len(merge_log)}")
        
        return merged_entities, merge_log
    
    def _create_merge_groups(self, similar_pairs: List[Tuple[Dict, Dict, float]]) -> List[List[Dict]]:
        """Benzer çiftlerden birleştirme grupları oluştur"""
        groups = []
        entity_to_group = {}
        
        for entity1, entity2, score in similar_pairs:
            group1 = entity_to_group.get(entity1['text'])
            group2 = entity_to_group.get(entity2['text'])
            
            if group1 is None and group2 is None:
                # Yeni grup oluştur
                new_group = [entity1, entity2]
                groups.append(new_group)
                entity_to_group[entity1['text']] = new_group
                entity_to_group[entity2['text']] = new_group
            elif group1 is not None and group2 is None:
                # entity2'yi group1'e ekle
                group1.append(entity2)
                entity_to_group[entity2['text']] = group1
            elif group1 is None and group2 is not None:
                # entity1'i group2'ye ekle
                group2.append(entity1)
                entity_to_group[entity1['text']] = group2
            elif group1 != group2:
                # İki grubu birleştir
                group1.extend(group2)
                for entity in group2:
                    entity_to_group[entity['text']] = group1
                groups.remove(group2)
        
        return groups
    
    def _select_primary_entity(self, entities: List[Dict]) -> Dict:
        """Grup içinden birincil varlığı seç"""
        # Seçim kriterleri:
        # 1. En uzun isim
        # 2. En az özel karakter
        # 3. En çok büyük harf (unvan göstergesi)
        
        best_entity = entities[0]
        best_score = self._calculate_primary_score(best_entity['text'])
        
        for entity in entities[1:]:
            score = self._calculate_primary_score(entity['text'])
            if score > best_score:
                best_score = score
                best_entity = entity
        
        return best_entity
    
    def _calculate_primary_score(self, text: str) -> float:
        """Birincil varlık seçimi için skor hesapla"""
        score = 0.0
        
        # Uzunluk bonusu
        score += len(text) * 0.1
        
        # Kelime sayısı bonusu
        score += len(text.split()) * 2.0
        
        # Büyük harf bonusu (unvan göstergesi)
        score += sum(1 for c in text if c.isupper()) * 0.5
        
        # Özel karakter cezası
        score -= len(re.findall(r'[^\w\s]', text)) * 0.5
        
        return score
    
    def get_statistics(self) -> Dict:
        """Fuzzy matching istatistiklerini döndür"""
        return {
            'similarity_threshold': self.similarity_threshold,
            'turkish_char_mappings': len(self.turkish_char_map),
            'supported_methods': ['ratio', 'partial_ratio', 'token_sort_ratio', 'token_set_ratio']
        }

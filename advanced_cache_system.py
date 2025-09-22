"""
Gelişmiş Cache Sistemi
Performansı artırmak için çok katmanlı cache
"""
import sys
import os
sys.path.append('bursa_baro_kg')

import time
import json
import hashlib
import pickle
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from functools import wraps
import threading
from collections import OrderedDict
import sqlite3
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

@dataclass
class CacheEntry:
    """Cache girişi"""
    key: str
    value: Any
    timestamp: float
    access_count: int
    ttl: float  # Time to live

class LRUCache:
    """LRU (Least Recently Used) Cache"""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.cache = OrderedDict()
        self.lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        """Cache'den değer al"""
        with self.lock:
            if key in self.cache:
                # LRU için sona taşı
                value = self.cache.pop(key)
                self.cache[key] = value
                return value
            return None
    
    def put(self, key: str, value: Any):
        """Cache'e değer ekle"""
        with self.lock:
            if key in self.cache:
                # Güncelle ve sona taşı
                self.cache.pop(key)
            elif len(self.cache) >= self.max_size:
                # En eski öğeyi sil
                self.cache.popitem(last=False)
            
            self.cache[key] = value
    
    def clear(self):
        """Cache'i temizle"""
        with self.lock:
            self.cache.clear()
    
    def size(self) -> int:
        """Cache boyutu"""
        return len(self.cache)

class PersistentCache:
    """Kalıcı SQLite cache"""
    
    def __init__(self, db_path: str = "cache.db"):
        self.db_path = db_path
        self.lock = threading.RLock()
        self._init_db()
    
    def _init_db(self):
        """Veritabanını başlat"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_entries (
                    key TEXT PRIMARY KEY,
                    value BLOB,
                    timestamp REAL,
                    access_count INTEGER,
                    ttl REAL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON cache_entries(timestamp)")
    
    def get(self, key: str) -> Optional[Any]:
        """Cache'den değer al"""
        with self.lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.execute(
                        "SELECT value, timestamp, ttl FROM cache_entries WHERE key = ?",
                        (key,)
                    )
                    row = cursor.fetchone()
                    
                    if row:
                        value_blob, timestamp, ttl = row
                        
                        # TTL kontrolü
                        if time.time() - timestamp > ttl:
                            self.delete(key)
                            return None
                        
                        # Access count güncelle
                        conn.execute(
                            "UPDATE cache_entries SET access_count = access_count + 1 WHERE key = ?",
                            (key,)
                        )
                        
                        return pickle.loads(value_blob)
                    
                    return None
                    
            except Exception as e:
                print(f"{Fore.RED}Cache get hatası: {e}")
                return None
    
    def put(self, key: str, value: Any, ttl: float = 3600):
        """Cache'e değer ekle"""
        with self.lock:
            try:
                value_blob = pickle.dumps(value)
                timestamp = time.time()
                
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("""
                        INSERT OR REPLACE INTO cache_entries 
                        (key, value, timestamp, access_count, ttl)
                        VALUES (?, ?, ?, 1, ?)
                    """, (key, value_blob, timestamp, ttl))
                    
            except Exception as e:
                print(f"{Fore.RED}Cache put hatası: {e}")
    
    def delete(self, key: str):
        """Cache'den sil"""
        with self.lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
            except Exception as e:
                print(f"{Fore.RED}Cache delete hatası: {e}")
    
    def cleanup_expired(self):
        """Süresi dolmuş girişleri temizle"""
        with self.lock:
            try:
                current_time = time.time()
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.execute(
                        "DELETE FROM cache_entries WHERE ? - timestamp > ttl",
                        (current_time,)
                    )
                    deleted_count = cursor.rowcount
                    return deleted_count
            except Exception as e:
                print(f"{Fore.RED}Cache cleanup hatası: {e}")
                return 0

class AdvancedCacheSystem:
    """Gelişmiş çok katmanlı cache sistemi"""
    
    def __init__(self, 
                 memory_cache_size: int = 1000,
                 persistent_cache_path: str = "advanced_cache.db"):
        
        # L1 Cache: Memory (en hızlı)
        self.memory_cache = LRUCache(memory_cache_size)
        
        # L2 Cache: Persistent (orta hızlı)
        self.persistent_cache = PersistentCache(persistent_cache_path)
        
        # Cache istatistikleri
        self.stats = {
            'memory_hits': 0,
            'persistent_hits': 0,
            'misses': 0,
            'puts': 0
        }
        
        print(f"{Fore.GREEN}🚀 Gelişmiş Cache Sistemi başlatıldı")
        print(f"{Fore.WHITE}   💾 Memory cache: {memory_cache_size} girdi")
        print(f"{Fore.WHITE}   💿 Persistent cache: {persistent_cache_path}")
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Cache anahtarı oluştur"""
        key_data = f"{prefix}:{args}:{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Çok katmanlı cache'den değer al"""
        # L1 Cache (Memory)
        value = self.memory_cache.get(key)
        if value is not None:
            self.stats['memory_hits'] += 1
            return value
        
        # L2 Cache (Persistent)
        value = self.persistent_cache.get(key)
        if value is not None:
            self.stats['persistent_hits'] += 1
            # L1 cache'e de ekle
            self.memory_cache.put(key, value)
            return value
        
        # Cache miss
        self.stats['misses'] += 1
        return None
    
    def put(self, key: str, value: Any, ttl: float = 3600):
        """Çok katmanlı cache'e değer ekle"""
        # Her iki katmana da ekle
        self.memory_cache.put(key, value)
        self.persistent_cache.put(key, value, ttl)
        self.stats['puts'] += 1
    
    def delete(self, key: str):
        """Tüm katmanlardan sil"""
        # Memory cache'den sil (LRU cache'de delete metodu yok, None koyalım)
        self.memory_cache.cache.pop(key, None)
        self.persistent_cache.delete(key)
    
    def clear_all(self):
        """Tüm cache'leri temizle"""
        self.memory_cache.clear()
        # Persistent cache için tüm tabloyu temizle
        with self.persistent_cache.lock:
            try:
                with sqlite3.connect(self.persistent_cache.db_path) as conn:
                    conn.execute("DELETE FROM cache_entries")
            except Exception as e:
                print(f"{Fore.RED}Cache clear hatası: {e}")
    
    def cleanup(self):
        """Süresi dolmuş girişleri temizle"""
        deleted = self.persistent_cache.cleanup_expired()
        print(f"{Fore.YELLOW}🧹 {deleted} süresi dolmuş cache girişi temizlendi")
        return deleted
    
    def get_stats(self) -> Dict:
        """Cache istatistikleri"""
        total_requests = sum([
            self.stats['memory_hits'],
            self.stats['persistent_hits'], 
            self.stats['misses']
        ])
        
        if total_requests > 0:
            hit_rate = (self.stats['memory_hits'] + self.stats['persistent_hits']) / total_requests
        else:
            hit_rate = 0.0
        
        return {
            **self.stats,
            'total_requests': total_requests,
            'hit_rate': hit_rate,
            'memory_cache_size': self.memory_cache.size()
        }
    
    def print_stats(self):
        """Cache istatistiklerini yazdır"""
        stats = self.get_stats()
        
        print(f"{Fore.CYAN}📊 CACHE İSTATİSTİKLERİ:")
        print(f"{Fore.WHITE}   💾 Memory hits: {stats['memory_hits']}")
        print(f"{Fore.WHITE}   💿 Persistent hits: {stats['persistent_hits']}")
        print(f"{Fore.WHITE}   ❌ Misses: {stats['misses']}")
        print(f"{Fore.WHITE}   📝 Puts: {stats['puts']}")
        print(f"{Fore.WHITE}   📊 Hit rate: {stats['hit_rate']*100:.1f}%")
        print(f"{Fore.WHITE}   📦 Memory cache size: {stats['memory_cache_size']}")

# Global cache instance
advanced_cache = AdvancedCacheSystem()

def cache_result(prefix: str, ttl: float = 3600):
    """Fonksiyon sonucunu cache'le (decorator)"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Cache anahtarı oluştur
            key = advanced_cache._generate_key(f"{prefix}:{func.__name__}", *args, **kwargs)
            
            # Cache'den dene
            cached_result = advanced_cache.get(key)
            if cached_result is not None:
                return cached_result
            
            # Fonksiyonu çalıştır ve cache'le
            result = func(*args, **kwargs)
            advanced_cache.put(key, result, ttl)
            
            return result
        return wrapper
    return decorator

# Örnek kullanım
@cache_result("nlp_processing", ttl=7200)  # 2 saat cache
def cached_nlp_process(text: str):
    """Cache'li NLP işleme"""
    from bursa_baro_kg.nlp.processor import NLPProcessor
    processor = NLPProcessor()
    return processor.process_text(text)

@cache_result("entity_search", ttl=1800)  # 30 dakika cache
def cached_entity_search(query: str, limit: int = 10):
    """Cache'li varlık arama"""
    from bursa_baro_kg.search.engine import SemanticSearchEngine
    engine = SemanticSearchEngine()
    try:
        results = engine.search_entities(query, limit)
        return results
    finally:
        engine.close()

def test_cache_performance():
    """Cache performansını test et"""
    print(f"{Fore.CYAN}🧪 CACHE PERFORMANS TESTİ")
    print("-" * 50)
    
    # Test verileri
    test_queries = [
        "metin öztosun",
        "bursa barosu", 
        "avukat",
        "başkan",
        "türkiye barolar birliği"
    ]
    
    # İlk çalıştırma (cache miss)
    print(f"{Fore.YELLOW}1. Cache miss testleri...")
    start_time = time.time()
    
    for query in test_queries:
        result = cached_entity_search(query, 5)
        print(f"{Fore.WHITE}   🔍 '{query}': {len(result)} sonuç")
    
    first_run_time = time.time() - start_time
    
    # İkinci çalıştırma (cache hit)
    print(f"\n{Fore.YELLOW}2. Cache hit testleri...")
    start_time = time.time()
    
    for query in test_queries:
        result = cached_entity_search(query, 5)
        print(f"{Fore.WHITE}   🔍 '{query}': {len(result)} sonuç")
    
    second_run_time = time.time() - start_time
    
    # Sonuçları göster
    speedup = first_run_time / second_run_time if second_run_time > 0 else 0
    
    print(f"\n{Fore.GREEN}📈 PERFORMANS SONUÇLARI:")
    print(f"{Fore.WHITE}   ⏱️ İlk çalıştırma: {first_run_time:.2f}s")
    print(f"{Fore.WHITE}   ⚡ Cache'li çalıştırma: {second_run_time:.2f}s")
    print(f"{Fore.WHITE}   🚀 Hızlanma: {speedup:.1f}x")
    
    # Cache istatistikleri
    advanced_cache.print_stats()

if __name__ == "__main__":
    test_cache_performance()

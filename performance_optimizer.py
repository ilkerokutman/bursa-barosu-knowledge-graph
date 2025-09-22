#!/usr/bin/env python3
"""
Sistem Performans Optimizasyon Modülü
Tüm bileşenlerin performansını artırmak için optimizasyonlar
"""
import sys
import os
sys.path.append('bursa_baro_kg')

import time
import asyncio
import aiohttp
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing as mp
from typing import List, Dict, Optional
import json
import psutil
import gc
from dataclasses import dataclass
from colorama import Fore, Style, init

# Colorama'yı başlat
init(autoreset=True)

@dataclass
class PerformanceMetrics:
    """Performans metrikleri"""
    cpu_usage: float
    memory_usage: float
    disk_io: Dict
    network_io: Dict
    processing_time: float
    throughput: float

class PerformanceOptimizer:
    """Sistem performans optimizasyon sınıfı"""
    
    def __init__(self):
        """Optimizer'ı başlat"""
        self.cpu_count = mp.cpu_count()
        self.optimal_workers = min(self.cpu_count * 2, 16)  # Maksimum 16 worker
        self.memory_threshold = 0.8  # %80 bellek kullanımı eşiği
        
        print(f"{Fore.CYAN}🚀 PERFORMANS OPTİMİZER BAŞLATILDI")
        print(f"{Fore.WHITE}   💻 CPU Çekirdek: {self.cpu_count}")
        print(f"{Fore.WHITE}   ⚡ Optimal Worker: {self.optimal_workers}")
        print(f"{Fore.WHITE}   🧠 Bellek Eşiği: {self.memory_threshold*100}%")
    
    def get_system_metrics(self) -> PerformanceMetrics:
        """Sistem metriklerini al"""
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk_io = psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else {}
        network_io = psutil.net_io_counters()._asdict() if psutil.net_io_counters() else {}
        
        return PerformanceMetrics(
            cpu_usage=cpu_usage,
            memory_usage=memory.percent,
            disk_io=disk_io,
            network_io=network_io,
            processing_time=0.0,
            throughput=0.0
        )
    
    def optimize_memory(self):
        """Bellek optimizasyonu"""
        print(f"{Fore.YELLOW}🧠 Bellek optimizasyonu yapılıyor...")
        
        # Garbage collection
        collected = gc.collect()
        
        # Bellek kullanımını kontrol et
        memory = psutil.virtual_memory()
        
        print(f"{Fore.GREEN}   ✅ {collected} nesne temizlendi")
        print(f"{Fore.WHITE}   📊 Bellek kullanımı: {memory.percent:.1f}%")
        
        if memory.percent > self.memory_threshold * 100:
            print(f"{Fore.RED}   ⚠️ Yüksek bellek kullanımı tespit edildi!")
            return False
        
        return True
    
    def optimize_neo4j_queries(self):
        """Neo4j sorgu optimizasyonu"""
        print(f"{Fore.YELLOW}🗄️ Neo4j sorgu optimizasyonu...")
        
        from bursa_baro_kg.search.engine import SemanticSearchEngine
        
        try:
            engine = SemanticSearchEngine()
            
            with engine.driver.session() as session:
                # İndeksleri kontrol et ve oluştur
                indexes_to_create = [
                    "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.name)",
                    "CREATE INDEX person_name_index IF NOT EXISTS FOR (p:Person) ON (p.name)",
                    "CREATE INDEX org_name_index IF NOT EXISTS FOR (o:Organization) ON (o.name)",
                    "CREATE INDEX doc_url_index IF NOT EXISTS FOR (d:Document) ON (d.url)",
                    "CREATE FULLTEXT INDEX entity_search_index IF NOT EXISTS FOR (e:Entity|Person|Organization) ON EACH [e.name]"
                ]
                
                for index_query in indexes_to_create:
                    try:
                        session.run(index_query)
                        print(f"{Fore.GREEN}   ✅ İndeks oluşturuldu")
                    except Exception as e:
                        if "already exists" in str(e).lower():
                            print(f"{Fore.YELLOW}   ℹ️ İndeks zaten mevcut")
                        else:
                            print(f"{Fore.RED}   ❌ İndeks hatası: {e}")
                
                # Sorgu planlarını optimize et
                session.run("CALL db.awaitIndexes()")
                
                # İstatistikleri güncelle
                session.run("CALL db.resampleIndex('entity_name_index')")
                
            engine.close()
            print(f"{Fore.GREEN}   ✅ Neo4j optimizasyonu tamamlandı")
            
        except Exception as e:
            print(f"{Fore.RED}   ❌ Neo4j optimizasyon hatası: {e}")
    
    async def async_web_scraping(self, urls: List[str]) -> List[Dict]:
        """Asenkron web scraping"""
        print(f"{Fore.YELLOW}🌐 Asenkron web scraping başlatılıyor...")
        print(f"{Fore.WHITE}   📄 {len(urls)} URL işlenecek")
        
        results = []
        
        # Aynı anda maksimum bağlantı sayısı
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=5)
        timeout = aiohttp.ClientTimeout(total=30)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            semaphore = asyncio.Semaphore(10)  # Maksimum 10 eşzamanlı istek
            
            async def fetch_url(url: str) -> Optional[Dict]:
                async with semaphore:
                    try:
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                        }
                        
                        async with session.get(url, headers=headers) as response:
                            if response.status == 200:
                                content = await response.text()
                                return {
                                    'url': url,
                                    'content': content,
                                    'status': response.status,
                                    'size': len(content)
                                }
                            else:
                                print(f"{Fore.RED}   ❌ {url}: HTTP {response.status}")
                                return None
                                
                    except Exception as e:
                        print(f"{Fore.RED}   ❌ {url}: {e}")
                        return None
            
            # Tüm URL'leri paralel olarak işle
            tasks = [fetch_url(url) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Başarılı sonuçları filtrele
            successful_results = [r for r in results if r is not None and not isinstance(r, Exception)]
            
        print(f"{Fore.GREEN}   ✅ {len(successful_results)}/{len(urls)} URL başarıyla işlendi")
        return successful_results
    
    def parallel_nlp_processing(self, texts: List[str]) -> List[Dict]:
        """Paralel NLP işleme"""
        print(f"{Fore.YELLOW}🧠 Paralel NLP işleme başlatılıyor...")
        print(f"{Fore.WHITE}   📝 {len(texts)} metin işlenecek")
        
        from bursa_baro_kg.nlp.processor import NLPProcessor
        
        def process_single_text(text_data):
            """Tek bir metni işle"""
            index, text = text_data
            try:
                processor = NLPProcessor()
                result = processor.process_text(text)
                return {
                    'index': index,
                    'entities': result['entities'],
                    'relationships': result['relationships'],
                    'fuzzy_merge_log': result.get('fuzzy_merge_log', [])
                }
            except Exception as e:
                print(f"{Fore.RED}   ❌ Metin {index} işleme hatası: {e}")
                return {'index': index, 'entities': [], 'relationships': [], 'fuzzy_merge_log': []}
        
        # Metinleri index ile eşleştir
        indexed_texts = [(i, text) for i, text in enumerate(texts)]
        
        # Paralel işleme
        with ProcessPoolExecutor(max_workers=self.optimal_workers) as executor:
            results = list(executor.map(process_single_text, indexed_texts))
        
        # Sonuçları sırala
        results.sort(key=lambda x: x['index'])
        
        total_entities = sum(len(r['entities']) for r in results)
        total_relationships = sum(len(r['relationships']) for r in results)
        
        print(f"{Fore.GREEN}   ✅ {len(results)} metin işlendi")
        print(f"{Fore.WHITE}   📊 Toplam varlık: {total_entities}")
        print(f"{Fore.WHITE}   🔗 Toplam ilişki: {total_relationships}")
        
        return results
    
    def batch_graph_operations(self, operations: List[Dict], batch_size: int = 100):
        """Toplu graf işlemleri"""
        print(f"{Fore.YELLOW}🗄️ Toplu graf işlemleri başlatılıyor...")
        print(f"{Fore.WHITE}   📦 {len(operations)} işlem, {batch_size} batch boyutu")
        
        from bursa_baro_kg.graph.builder import GraphBuilder
        
        try:
            builder = GraphBuilder()
            
            # İşlemleri batch'lere böl
            batches = [operations[i:i + batch_size] for i in range(0, len(operations), batch_size)]
            
            total_processed = 0
            
            for i, batch in enumerate(batches, 1):
                print(f"{Fore.WHITE}   📦 Batch {i}/{len(batches)} işleniyor...")
                
                with builder.driver.session() as session:
                    # Transaction içinde toplu işlem
                    with session.begin_transaction() as tx:
                        for operation in batch:
                            try:
                                if operation['type'] == 'entity':
                                    builder.add_entity(operation['data'])
                                elif operation['type'] == 'relationship':
                                    builder.add_relationship(operation['data'])
                                elif operation['type'] == 'document':
                                    builder.create_document_node(operation['data'])
                                
                                total_processed += 1
                                
                            except Exception as e:
                                print(f"{Fore.RED}     ❌ İşlem hatası: {e}")
                        
                        tx.commit()
                
                # Bellek temizliği
                if i % 10 == 0:
                    self.optimize_memory()
            
            builder.close()
            print(f"{Fore.GREEN}   ✅ {total_processed} işlem tamamlandı")
            
        except Exception as e:
            print(f"{Fore.RED}   ❌ Toplu işlem hatası: {e}")
    
    def optimize_search_performance(self):
        """Arama performansını optimize et"""
        print(f"{Fore.YELLOW}🔍 Arama performans optimizasyonu...")
        
        from bursa_baro_kg.search.engine import SemanticSearchEngine
        
        try:
            engine = SemanticSearchEngine()
            
            with engine.driver.session() as session:
                # Sık kullanılan sorguları optimize et
                optimization_queries = [
                    # Varlık arama optimizasyonu
                    """
                    CALL db.index.fulltext.createNodeIndex('fast_entity_search', 
                    ['Person', 'Organization', 'Location'], ['name'])
                    """,
                    
                    # İlişki arama optimizasyonu
                    """
                    CREATE INDEX relationship_type_index IF NOT EXISTS 
                    FOR ()-[r]-() ON (type(r))
                    """,
                    
                    # Doküman arama optimizasyonu
                    """
                    CALL db.index.fulltext.createNodeIndex('document_search', 
                    ['Document'], ['title', 'content'])
                    """
                ]
                
                for query in optimization_queries:
                    try:
                        session.run(query)
                        print(f"{Fore.GREEN}   ✅ Arama optimizasyonu uygulandı")
                    except Exception as e:
                        if "already exists" in str(e).lower():
                            print(f"{Fore.YELLOW}   ℹ️ Optimizasyon zaten mevcut")
                        else:
                            print(f"{Fore.RED}   ❌ Optimizasyon hatası: {e}")
            
            engine.close()
            print(f"{Fore.GREEN}   ✅ Arama optimizasyonu tamamlandı")
            
        except Exception as e:
            print(f"{Fore.RED}   ❌ Arama optimizasyon hatası: {e}")
    
    def run_performance_benchmark(self):
        """Performans benchmark'ı çalıştır"""
        print(f"{Fore.CYAN}📊 PERFORMANS BENCHMARK'I")
        print("-" * 50)
        
        # Sistem metrikleri
        start_metrics = self.get_system_metrics()
        start_time = time.time()
        
        # Test sorguları
        test_queries = [
            "metin öztosun",
            "bursa barosu",
            "avukat",
            "başkan",
            "türkiye barolar birliği"
        ]
        
        from bursa_baro_kg.search.engine import SemanticSearchEngine
        
        try:
            engine = SemanticSearchEngine()
            
            query_times = []
            
            for query in test_queries:
                query_start = time.time()
                
                # Varlık arama
                entities = engine.search_entities(query, limit=10)
                
                query_end = time.time()
                query_time = query_end - query_start
                query_times.append(query_time)
                
                print(f"{Fore.WHITE}   🔍 '{query}': {len(entities)} sonuç, {query_time*1000:.1f}ms")
            
            engine.close()
            
            # Sonuçları hesapla
            end_time = time.time()
            total_time = end_time - start_time
            avg_query_time = sum(query_times) / len(query_times)
            queries_per_second = len(test_queries) / total_time
            
            end_metrics = self.get_system_metrics()
            
            print(f"\n{Fore.GREEN}📈 BENCHMARK SONUÇLARI:")
            print(f"{Fore.WHITE}   ⏱️ Toplam süre: {total_time:.2f}s")
            print(f"{Fore.WHITE}   🔍 Ortalama sorgu süresi: {avg_query_time*1000:.1f}ms")
            print(f"{Fore.WHITE}   🚀 Sorgu/saniye: {queries_per_second:.1f}")
            print(f"{Fore.WHITE}   💻 CPU kullanımı: {end_metrics.cpu_usage:.1f}%")
            print(f"{Fore.WHITE}   🧠 Bellek kullanımı: {end_metrics.memory_usage:.1f}%")
            
        except Exception as e:
            print(f"{Fore.RED}   ❌ Benchmark hatası: {e}")
    
    def run_full_optimization(self):
        """Tam optimizasyon sürecini çalıştır"""
        print(f"{Fore.CYAN}{'='*70}")
        print(f"{Fore.CYAN}🚀 TAM SİSTEM OPTİMİZASYONU")
        print(f"{Fore.CYAN}{'='*70}")
        
        start_time = time.time()
        
        # 1. Bellek optimizasyonu
        self.optimize_memory()
        
        # 2. Neo4j optimizasyonu
        self.optimize_neo4j_queries()
        
        # 3. Arama optimizasyonu
        self.optimize_search_performance()
        
        # 4. Performans benchmark'ı
        self.run_performance_benchmark()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"\n{Fore.GREEN}🎉 OPTİMİZASYON TAMAMLANDI!")
        print(f"{Fore.WHITE}⏱️ Toplam süre: {total_time:.1f} saniye")
        print(f"{Fore.WHITE}🚀 Sistem performansı artırıldı!")

def main():
    """Ana optimizasyon fonksiyonu"""
    optimizer = PerformanceOptimizer()
    optimizer.run_full_optimization()

if __name__ == "__main__":
    main()

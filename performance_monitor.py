#!/usr/bin/env python3
"""
Gerçek Zamanlı Performans Monitörü
Sistemin performansını sürekli izler ve raporlar
"""
import sys
import os
sys.path.append('bursa_baro_kg')

import time
import threading
import psutil
import json
from datetime import datetime, timedelta
from typing import Dict, List
from dataclasses import dataclass, asdict
from colorama import Fore, Style, init
import matplotlib.pyplot as plt
import numpy as np

# Colorama'yı başlat
init(autoreset=True)

@dataclass
class SystemSnapshot:
    """Sistem anlık görüntüsü"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_read_mb: float
    disk_write_mb: float
    network_sent_mb: float
    network_recv_mb: float
    active_connections: int

@dataclass
class ApplicationMetrics:
    """Uygulama metrikleri"""
    timestamp: float
    neo4j_queries: int
    cache_hits: int
    cache_misses: int
    avg_query_time_ms: float
    active_sessions: int
    processed_entities: int
    processed_relationships: int

class PerformanceMonitor:
    """Performans monitörü"""
    
    def __init__(self, monitoring_interval: float = 5.0):
        """
        Monitörü başlat
        
        Args:
            monitoring_interval: İzleme aralığı (saniye)
        """
        self.monitoring_interval = monitoring_interval
        self.is_monitoring = False
        self.monitor_thread = None
        
        # Veri depolama
        self.system_snapshots: List[SystemSnapshot] = []
        self.app_metrics: List[ApplicationMetrics] = []
        
        # Başlangıç değerleri
        self.start_time = time.time()
        self.initial_disk_io = psutil.disk_io_counters()
        self.initial_network_io = psutil.net_io_counters()
        
        print(f"{Fore.GREEN}📊 Performans Monitörü başlatıldı")
        print(f"{Fore.WHITE}   ⏱️ İzleme aralığı: {monitoring_interval}s")
    
    def get_system_snapshot(self) -> SystemSnapshot:
        """Sistem anlık görüntüsü al"""
        # CPU ve bellek
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Disk I/O
        disk_io = psutil.disk_io_counters()
        if disk_io and self.initial_disk_io:
            disk_read_mb = (disk_io.read_bytes - self.initial_disk_io.read_bytes) / (1024 * 1024)
            disk_write_mb = (disk_io.write_bytes - self.initial_disk_io.write_bytes) / (1024 * 1024)
        else:
            disk_read_mb = disk_write_mb = 0
        
        # Network I/O
        network_io = psutil.net_io_counters()
        if network_io and self.initial_network_io:
            network_sent_mb = (network_io.bytes_sent - self.initial_network_io.bytes_sent) / (1024 * 1024)
            network_recv_mb = (network_io.bytes_recv - self.initial_network_io.bytes_recv) / (1024 * 1024)
        else:
            network_sent_mb = network_recv_mb = 0
        
        # Aktif bağlantılar
        try:
            active_connections = len(psutil.net_connections())
        except:
            active_connections = 0
        
        return SystemSnapshot(
            timestamp=time.time(),
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_used_gb=memory.used / (1024**3),
            memory_total_gb=memory.total / (1024**3),
            disk_read_mb=disk_read_mb,
            disk_write_mb=disk_write_mb,
            network_sent_mb=network_sent_mb,
            network_recv_mb=network_recv_mb,
            active_connections=active_connections
        )
    
    def get_neo4j_metrics(self) -> Dict:
        """Neo4j metriklerini al"""
        try:
            from bursa_baro_kg.search.engine import SemanticSearchEngine
            
            engine = SemanticSearchEngine()
            
            with engine.driver.session() as session:
                # Aktif sorgu sayısı
                result = session.run("CALL dbms.listQueries() YIELD query RETURN count(query) as active_queries")
                active_queries = result.single()['active_queries']
                
                # Toplam düğüm ve ilişki sayısı
                result = session.run("MATCH (n) RETURN count(n) as total_nodes")
                total_nodes = result.single()['total_nodes']
                
                result = session.run("MATCH ()-[r]->() RETURN count(r) as total_relationships")
                total_relationships = result.single()['total_relationships']
                
                # Cache istatistikleri
                cache_stats = engine.cache.get_stats() if hasattr(engine.cache, 'get_stats') else {}
                
            engine.close()
            
            return {
                'active_queries': active_queries,
                'total_nodes': total_nodes,
                'total_relationships': total_relationships,
                'cache_stats': cache_stats
            }
            
        except Exception as e:
            print(f"{Fore.RED}Neo4j metrik hatası: {e}")
            return {}
    
    def collect_app_metrics(self) -> ApplicationMetrics:
        """Uygulama metriklerini topla"""
        neo4j_metrics = self.get_neo4j_metrics()
        
        return ApplicationMetrics(
            timestamp=time.time(),
            neo4j_queries=neo4j_metrics.get('active_queries', 0),
            cache_hits=neo4j_metrics.get('cache_stats', {}).get('hits', 0),
            cache_misses=neo4j_metrics.get('cache_stats', {}).get('misses', 0),
            avg_query_time_ms=0.0,  # Bu değer ayrıca hesaplanacak
            active_sessions=1,  # Basit implementasyon
            processed_entities=neo4j_metrics.get('total_nodes', 0),
            processed_relationships=neo4j_metrics.get('total_relationships', 0)
        )
    
    def monitoring_loop(self):
        """İzleme döngüsü"""
        while self.is_monitoring:
            try:
                # Sistem snapshot'ı al
                system_snapshot = self.get_system_snapshot()
                self.system_snapshots.append(system_snapshot)
                
                # Uygulama metriklerini al
                app_metrics = self.collect_app_metrics()
                self.app_metrics.append(app_metrics)
                
                # Eski verileri temizle (son 1 saat)
                cutoff_time = time.time() - 3600
                self.system_snapshots = [s for s in self.system_snapshots if s.timestamp > cutoff_time]
                self.app_metrics = [m for m in self.app_metrics if m.timestamp > cutoff_time]
                
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                print(f"{Fore.RED}Monitoring hatası: {e}")
                time.sleep(self.monitoring_interval)
    
    def start_monitoring(self):
        """İzlemeyi başlat"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitor_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            self.monitor_thread.start()
            print(f"{Fore.GREEN}📊 Performans izleme başlatıldı")
    
    def stop_monitoring(self):
        """İzlemeyi durdur"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=5)
            print(f"{Fore.YELLOW}📊 Performans izleme durduruldu")
    
    def get_current_stats(self) -> Dict:
        """Mevcut istatistikleri al"""
        if not self.system_snapshots:
            return {}
        
        latest_system = self.system_snapshots[-1]
        latest_app = self.app_metrics[-1] if self.app_metrics else None
        
        # Son 5 dakikalık ortalamalar
        five_min_ago = time.time() - 300
        recent_snapshots = [s for s in self.system_snapshots if s.timestamp > five_min_ago]
        
        if recent_snapshots:
            avg_cpu = sum(s.cpu_percent for s in recent_snapshots) / len(recent_snapshots)
            avg_memory = sum(s.memory_percent for s in recent_snapshots) / len(recent_snapshots)
        else:
            avg_cpu = avg_memory = 0
        
        return {
            'current': {
                'cpu_percent': latest_system.cpu_percent,
                'memory_percent': latest_system.memory_percent,
                'memory_used_gb': latest_system.memory_used_gb,
                'active_connections': latest_system.active_connections
            },
            'averages_5min': {
                'cpu_percent': avg_cpu,
                'memory_percent': avg_memory
            },
            'application': {
                'neo4j_queries': latest_app.neo4j_queries if latest_app else 0,
                'cache_hits': latest_app.cache_hits if latest_app else 0,
                'cache_misses': latest_app.cache_misses if latest_app else 0,
                'processed_entities': latest_app.processed_entities if latest_app else 0,
                'processed_relationships': latest_app.processed_relationships if latest_app else 0
            },
            'uptime_seconds': time.time() - self.start_time
        }
    
    def print_live_stats(self):
        """Canlı istatistikleri yazdır"""
        stats = self.get_current_stats()
        
        if not stats:
            print(f"{Fore.YELLOW}Henüz veri yok...")
            return
        
        current = stats['current']
        avg_5min = stats['averages_5min']
        app = stats['application']
        uptime = stats['uptime_seconds']
        
        # Uptime formatı
        uptime_str = str(timedelta(seconds=int(uptime)))
        
        print(f"\n{Fore.CYAN}{'='*60}")
        print(f"{Fore.CYAN}📊 CANLI PERFORMANS İSTATİSTİKLERİ")
        print(f"{Fore.CYAN}{'='*60}")
        
        print(f"{Fore.YELLOW}🖥️  SİSTEM:")
        print(f"{Fore.WHITE}   💻 CPU: {current['cpu_percent']:.1f}% (5dk ort: {avg_5min['cpu_percent']:.1f}%)")
        print(f"{Fore.WHITE}   🧠 Bellek: {current['memory_percent']:.1f}% ({current['memory_used_gb']:.1f}GB)")
        print(f"{Fore.WHITE}   🌐 Aktif bağlantı: {current['active_connections']}")
        print(f"{Fore.WHITE}   ⏱️ Uptime: {uptime_str}")
        
        print(f"\n{Fore.YELLOW}🗄️  VERİTABANI:")
        print(f"{Fore.WHITE}   🔍 Aktif sorgu: {app['neo4j_queries']}")
        print(f"{Fore.WHITE}   👤 Varlık sayısı: {app['processed_entities']:,}")
        print(f"{Fore.WHITE}   🔗 İlişki sayısı: {app['processed_relationships']:,}")
        
        print(f"\n{Fore.YELLOW}💾 CACHE:")
        print(f"{Fore.WHITE}   ✅ Hit: {app['cache_hits']}")
        print(f"{Fore.WHITE}   ❌ Miss: {app['cache_misses']}")
        
        total_cache_requests = app['cache_hits'] + app['cache_misses']
        if total_cache_requests > 0:
            hit_rate = (app['cache_hits'] / total_cache_requests) * 100
            print(f"{Fore.WHITE}   📊 Hit rate: {hit_rate:.1f}%")
    
    def save_metrics_to_file(self, filename: str = None):
        """Metrikleri dosyaya kaydet"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_metrics_{timestamp}.json"
        
        data = {
            'system_snapshots': [asdict(s) for s in self.system_snapshots],
            'app_metrics': [asdict(m) for m in self.app_metrics],
            'summary': self.get_current_stats()
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"{Fore.GREEN}📁 Metrikler kaydedildi: {filename}")
    
    def run_performance_stress_test(self, duration_seconds: int = 60):
        """Performans stres testi"""
        print(f"{Fore.CYAN}🔥 PERFORMANS STRES TESTİ")
        print(f"{Fore.WHITE}   ⏱️ Süre: {duration_seconds} saniye")
        print("-" * 50)
        
        # İzlemeyi başlat
        self.start_monitoring()
        
        # Test sorguları
        test_queries = [
            "metin öztosun", "bursa barosu", "avukat", "başkan", 
            "türkiye barolar birliği", "komisyon", "yönetim", 
            "hukuk", "adalet", "mahkeme"
        ]
        
        start_time = time.time()
        query_count = 0
        
        try:
            from bursa_baro_kg.search.engine import SemanticSearchEngine
            
            while time.time() - start_time < duration_seconds:
                engine = SemanticSearchEngine()
                
                for query in test_queries:
                    try:
                        results = engine.search_entities(query, limit=5)
                        query_count += 1
                        
                        if query_count % 10 == 0:
                            elapsed = time.time() - start_time
                            qps = query_count / elapsed
                            print(f"{Fore.WHITE}   📊 {query_count} sorgu, {qps:.1f} QPS")
                        
                        time.sleep(0.1)  # Kısa bekleme
                        
                    except Exception as e:
                        print(f"{Fore.RED}   ❌ Sorgu hatası: {e}")
                
                engine.close()
        
        except KeyboardInterrupt:
            print(f"{Fore.YELLOW}   ⚠️ Test kullanıcı tarafından durduruldu")
        
        # Test sonuçları
        total_time = time.time() - start_time
        avg_qps = query_count / total_time if total_time > 0 else 0
        
        print(f"\n{Fore.GREEN}📈 STRES TESTİ SONUÇLARI:")
        print(f"{Fore.WHITE}   ⏱️ Toplam süre: {total_time:.1f}s")
        print(f"{Fore.WHITE}   🔍 Toplam sorgu: {query_count}")
        print(f"{Fore.WHITE}   🚀 Ortalama QPS: {avg_qps:.1f}")
        
        # Final istatistikler
        self.print_live_stats()
        
        # Metrikleri kaydet
        self.save_metrics_to_file()

def main():
    """Ana fonksiyon"""
    monitor = PerformanceMonitor(monitoring_interval=2.0)
    
    try:
        print(f"{Fore.CYAN}Performans monitörü başlatılıyor...")
        print(f"{Fore.WHITE}Ctrl+C ile durdurun")
        
        # Stres testi çalıştır
        monitor.run_performance_stress_test(duration_seconds=30)
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Monitör durduruluyor...")
    finally:
        monitor.stop_monitoring()

if __name__ == "__main__":
    main()

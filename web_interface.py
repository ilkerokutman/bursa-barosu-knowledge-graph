#!/usr/bin/env python3
"""
Bursa Barosu Bilgi Grafı Web Arayüzü
Flask tabanlı web uygulaması
"""
import sys
import os
sys.path.append('bursa_baro_kg')

from flask import Flask, render_template, request, jsonify
from bursa_baro_kg.search.engine import SemanticSearchEngine
import json
import time
from datetime import datetime

app = Flask(__name__)

# Global arama motoru
search_engine = None

def init_search_engine():
    """Arama motorunu başlat"""
    global search_engine
    if search_engine is None:
        try:
            search_engine = SemanticSearchEngine()
            print("✅ Arama motoru başlatıldı")
        except Exception as e:
            print(f"❌ Arama motoru hatası: {e}")
            search_engine = None
    return search_engine

@app.route('/')
def index():
    """Ana sayfa"""
    return render_template('index.html')

@app.route('/graph')
def graph():
    """Graf görselleştirme sayfası"""
    return render_template('graph.html')

@app.route('/search', methods=['POST'])
def search():
    """Arama API endpoint'i"""
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        search_type = data.get('type', 'entity')
        limit = int(data.get('limit', 10))
        
        if not query:
            return jsonify({'error': 'Arama terimi boş olamaz'}), 400
        
        engine = init_search_engine()
        if not engine:
            return jsonify({'error': 'Arama motoru başlatılamadı'}), 500
        
        start_time = time.time()
        
        results = {
            'query': query,
            'type': search_type,
            'entities': [],
            'relationships': [],
            'stats': {},
            'response_time': 0
        }
        
        # Varlık arama
        if search_type in ['entity', 'all']:
            entities = engine.search_entities(query, limit=limit)
            results['entities'] = entities
        
        # İlişki arama
        if search_type in ['relationship', 'all']:
            relationships = engine.search_relationships(query, limit=limit)
            results['relationships'] = relationships
        
        # Graf istatistikleri
        if search_type == 'stats':
            stats = engine.get_graph_statistics()
            results['stats'] = stats
        
        end_time = time.time()
        results['response_time'] = round((end_time - start_time) * 1000, 2)  # ms
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': f'Arama hatası: {str(e)}'}), 500

@app.route('/stats')
def stats():
    """Graf istatistikleri - Cache'siz"""
    try:
        engine = init_search_engine()
        if not engine:
            return jsonify({'error': 'Arama motoru başlatılamadı'}), 500
        
        # Cache'i temizle
        if hasattr(engine.cache, 'clear'):
            engine.cache.clear()
        
        # İstatistikleri yeniden hesapla
        with engine.driver.session() as session:
            # Toplam düğüm sayısı
            result = session.run("MATCH (n) RETURN count(n) as total_nodes")
            total_nodes = result.single()['total_nodes']
            
            # Toplam ilişki sayısı
            result = session.run("MATCH ()-[r]->() RETURN count(r) as total_relationships")
            total_relationships = result.single()['total_relationships']
            
            # Düğüm türlerine göre dağılım
            result = session.run("""
                MATCH (n) 
                RETURN labels(n)[0] as label, count(n) as count 
                ORDER BY count DESC
            """)
            node_types = {record['label']: record['count'] for record in result}
            
            stats = {
                'total_nodes': total_nodes,
                'total_relationships': total_relationships,
                'node_types': node_types,
                'timestamp': time.time()
            }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': f'İstatistik hatası: {str(e)}'}), 500

@app.route('/api/graph-data')
def graph_data():
    """Graf verilerini JSON formatında döndür"""
    try:
        engine = init_search_engine()
        if not engine:
            return jsonify({'error': 'Arama motoru başlatılamadı'}), 500
        
        # Query parametrelerini al
        query = request.args.get('query', '').strip()
        node_type = request.args.get('type', '')
        limit = int(request.args.get('limit', 50))
        
        with engine.driver.session() as session:
            # Temel sorgu
            base_query = """
                MATCH (n)
                WHERE NOT 'Document' IN labels(n)
            """
            
            # Filtreleme koşulları
            conditions = []
            params = {'limit': limit}
            
            if query:
                conditions.append("toLower(n.name) CONTAINS toLower($query)")
                params['query'] = query
            
            if node_type and node_type != 'all':
                conditions.append(f"'{node_type}' IN labels(n)")
            
            # Koşulları ekle
            if conditions:
                base_query += " AND " + " AND ".join(conditions)
            
            # Düğümleri al
            nodes_query = base_query + """
                WITH n, COUNT { (n)-[]-() } as degree
                ORDER BY degree DESC
                LIMIT $limit
                RETURN id(n) as id, n.name as name, labels(n)[0] as type, degree
            """
            
            nodes_result = session.run(nodes_query, params)
            
            nodes = []
            node_ids = set()
            for record in nodes_result:
                node_id = record['id']
                nodes.append({
                    'id': node_id,
                    'name': record['name'],
                    'type': record['type'],
                    'degree': record['degree'],
                    'highlighted': bool(query and query.lower() in record['name'].lower())
                })
                node_ids.add(node_id)
            
            # Bu düğümler arasındaki ilişkileri al
            if node_ids:
                edges_result = session.run("""
                    MATCH (a)-[r]->(b)
                    WHERE id(a) IN $node_ids AND id(b) IN $node_ids
                    RETURN id(a) as source, id(b) as target, type(r) as type, 
                           r.confidence as confidence
                    LIMIT 200
                """, node_ids=list(node_ids))
                
                edges = []
                for record in edges_result:
                    edges.append({
                        'source': record['source'],
                        'target': record['target'],
                        'type': record['type'],
                        'confidence': record['confidence'] or 0.5
                    })
            else:
                edges = []
            
            return jsonify({
                'nodes': nodes,
                'edges': edges,
                'query': query,
                'type': node_type,
                'total_found': len(nodes)
            })
            
    except Exception as e:
        return jsonify({'error': f'Graf veri hatası: {str(e)}'}), 500

@app.route('/health')
def health():
    """Sistem durumu"""
    try:
        engine = init_search_engine()
        status = 'healthy' if engine else 'unhealthy'
        
        return jsonify({
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    # Templates klasörünü oluştur
    templates_dir = 'templates'
    if not os.path.exists(templates_dir):
        os.makedirs(templates_dir)
    
    print("🌐 Bursa Barosu Bilgi Grafı Web Arayüzü")
    print("📍 http://localhost:8000")
    print("🔍 Arama yapmak için web tarayıcınızı açın")
    
    app.run(host='0.0.0.0', port=8000, debug=True)

from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_cors import CORS
from database import Database
from config import Config
from sync_service import SyncService
from apscheduler.schedulers.background import BackgroundScheduler
import atexit
import threading

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

db = Database()
sync_service = SyncService()

# ========== INSTANT SYNC HELPER ==========

def trigger_instant_sync():
    """
    Trigger instant sync di background thread
    Dipanggil setiap kali ada Create/Update/Delete
    """
    def run_sync():
        try:
            sync_service.sync_to_remote(instant=True)
        except Exception as e:
            print(f"❌ Instant sync error: {e}")
    
    # Jalankan di thread terpisah supaya tidak blocking
    thread = threading.Thread(target=run_sync)
    thread.daemon = True
    thread.start()

# ========== BACKUP SCHEDULER ==========

def scheduled_sync():
    """Backup sync kalau instant sync gagal"""
    sync_service.sync_to_remote(instant=False)

scheduler = BackgroundScheduler()
scheduler.add_job(
    func=scheduled_sync,
    trigger="interval",
    seconds=Config.SYNC_INTERVAL
)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

# ========== WEB ROUTES ==========

@app.route('/')
def index():
    """Halaman utama"""
    items = db.get_all_barang()
    remote_count = len(Config.get_remote_vps_list())
    return render_template('index.html', items=items, remote_count=remote_count)

@app.route('/add', methods=['POST'])
def add():
    """Tambah barang baru"""
    nama = request.form.get('nama')
    stok = request.form.get('stok')
    if nama and stok:
        db.add_barang(nama, int(stok))
        # ⚡ INSTANT SYNC
        trigger_instant_sync()
    return redirect(url_for('index'))

@app.route('/delete/<int:item_id>')
def delete(item_id):
    """Hapus barang"""
    db.delete_barang(item_id)
    # ⚡ INSTANT SYNC
    trigger_instant_sync()
    return redirect(url_for('index'))

@app.route('/update/<int:item_id>', methods=['POST'])
def update(item_id):
    """Update barang"""
    nama = request.form.get('nama')
    stok = request.form.get('stok')
    if nama and stok:
        db.update_barang(item_id, nama, int(stok))
        # ⚡ INSTANT SYNC
        trigger_instant_sync()
    return redirect(url_for('index'))

# ========== API ENDPOINTS ==========

@app.route('/api/barang', methods=['GET'])
def api_get_barang():
    """API: Get all barang"""
    items = db.get_all_barang()
    return jsonify({
        'success': True,
        'data': items
    })

@app.route('/api/sync/receive', methods=['POST'])
def api_receive_sync():
    """API: Terima data sync dari VPS remote"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        barang_id = data.get('id')
        nama = data.get('nama')
        stok = data.get('stok')
        
        if not all([barang_id, nama, stok is not None]):
            return jsonify({
                'success': False,
                'message': 'Missing required fields: id, nama, stok'
            }), 400
        
        success = db.upsert_barang(barang_id, nama, stok)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Data synced: {nama}'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to sync data'
            }), 500
            
    except Exception as e:
        print(f"❌ Error in receive_sync: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/sync/manual', methods=['POST'])
def api_manual_sync():
    """API: Trigger manual sync"""
    try:
        trigger_instant_sync()
        return jsonify({
            'success': True,
            'message': 'Manual sync triggered'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/sync/status', methods=['GET'])
def api_sync_status():
    """API: Get sync status"""
    unsynced = db.get_unsynced_barang()
    remote_urls = Config.get_remote_vps_list()
    return jsonify({
        'success': True,
        'unsynced_count': len(unsynced),
        'unsynced_items': unsynced,
        'remote_vps_count': len(remote_urls),
        'remote_vps_urls': remote_urls
    })

# ========== RUN APP ==========

if __name__ == '__main__':
    remote_count = len(Config.get_remote_vps_list())
    
    print("=" * 60)
    print("🚀 Starting Inventory Sync Application")
    print(f"📍 Server: http://0.0.0.0:{Config.PORT}")
    print(f"⚡ Instant sync: ENABLED")
    print(f"🔄 Backup sync: Every {Config.SYNC_INTERVAL} seconds")
    print(f"🌐 Remote VPS: {remote_count} configured")
    for i, url in enumerate(Config.get_remote_vps_list(), 1):
        print(f"   {i}. {url}")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
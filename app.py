from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_cors import CORS
from database import Database
from config import Config
from sync_service import SyncService
from apscheduler.schedulers.background import BackgroundScheduler
import atexit

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)  # Enable CORS untuk terima request dari VPS lain

db = Database()
sync_service = SyncService()

# ========== SCHEDULER UNTUK AUTO-SYNC ==========
def scheduled_sync():
    """Function yang dijalankan scheduler setiap interval"""
    print("\n⏰ Running scheduled sync...")
    sync_service.sync_to_remote()

# Setup scheduler
scheduler = BackgroundScheduler()
scheduler.add_job(
    func=scheduled_sync,
    trigger="interval",
    seconds=Config.SYNC_INTERVAL
)
scheduler.start()

# Shutdown scheduler saat app ditutup
atexit.register(lambda: scheduler.shutdown())

# ========== WEB ROUTES (untuk UI) ==========

@app.route('/')
def index():
    """Halaman utama - tampilkan semua barang"""
    items = db.get_all_barang()
    return render_template('index.html', items=items)

@app.route('/add', methods=['POST'])
def add():
    """Tambah barang baru"""
    nama = request.form.get('nama')
    stok = request.form.get('stok')
    if nama and stok:
        db.add_barang(nama, int(stok))
    return redirect(url_for('index'))

@app.route('/delete/<int:item_id>')
def delete(item_id):
    """Hapus barang"""
    db.delete_barang(item_id)
    return redirect(url_for('index'))

@app.route('/update/<int:item_id>', methods=['POST'])
def update(item_id):
    """Update barang"""
    nama = request.form.get('nama')
    stok = request.form.get('stok')
    if nama and stok:
        db.update_barang(item_id, nama, int(stok))
    return redirect(url_for('index'))

# ========== API ENDPOINTS (untuk Sync) ==========

@app.route('/api/barang', methods=['GET'])
def api_get_barang():
    """API: Get all barang (JSON)"""
    items = db.get_all_barang()
    return jsonify({
        'success': True,
        'data': items
    })

@app.route('/api/sync/receive', methods=['POST'])
def api_receive_sync():
    """
    API: Terima data sync dari VPS remote
    Expected JSON: {
        'id': int,
        'nama': str,
        'stok': int,
        'updated_at': str (optional)
    }
    """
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
        
        # Simpan/update data dari remote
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
        sync_service.sync_to_remote()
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
    return jsonify({
        'success': True,
        'unsynced_count': len(unsynced),
        'unsynced_items': unsynced
    })

# ========== RUN APP ==========

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Starting Inventory Sync Application")
    print(f"📍 Server: http://0.0.0.0:{Config.PORT}")
    print(f"🔄 Auto-sync interval: {Config.SYNC_INTERVAL} seconds")
    print(f"🌐 Remote VPS: {Config.REMOTE_VPS_URL}")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
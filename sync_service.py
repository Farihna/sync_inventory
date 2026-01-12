import requests
from datetime import datetime
from database import Database
from config import Config
import time

class SyncService:
    def __init__(self):
        self.db = Database()
        self.remote_urls = Config.get_remote_vps_list()
    
    def sync_to_remote(self, instant=False):
        """
        Kirim data yang belum sync ke SEMUA VPS remote
        
        Args:
            instant (bool): True jika dipanggil dari instant trigger
        """

        if not self.remote_urls or len(self.remote_urls) == 0:
            if not instant:
                print("⚠️  No remote VPS configured, skipping sync")
            return True
    
        unsynced = self.db.get_unsynced_barang()
        
        if not unsynced:
            if not instant:  # Hanya print kalau bukan instant sync
                print("✅ No data to sync (all synced)")
            return True
        
        sync_type = "⚡ INSTANT" if instant else "⏰ SCHEDULED"
        print(f"\n{sync_type} SYNC - {datetime.now().strftime('%H:%M:%S')}")
        print(f"📤 Syncing {len(unsynced)} items to {len(self.remote_urls)} remote VPS...")
        
        if not self.remote_urls:
            print("⚠️  No remote VPS configured!")
            return False
        
        total_success = 0
        total_failed = 0
        
        for item in unsynced:
            item_synced_to_all = True
            
            for remote_url in self.remote_urls:
                try:
                    payload = {
                        'id': item['id'],
                        'nama': item['nama'],
                        'stok': item['stok'],
                        'updated_at': item['updated_at']
                    }
                    
                    if instant:
                        print(f"  ⚡ Syncing: {item['nama']} → {remote_url}")
                    
                    response = requests.post(
                        f"{remote_url}/api/sync/receive",
                        json=payload,
                        timeout=3  # Lebih cepat untuk instant sync
                    )
                    
                    if response.status_code == 200:
                        print(f"  ✅ Synced to {remote_url}")
                    else:
                        print(f"  ⚠️  Failed: HTTP {response.status_code}")
                        item_synced_to_all = False
                        
                except requests.exceptions.ConnectionError:
                    print(f"  ❌ Cannot reach {remote_url}")
                    item_synced_to_all = False
                    
                except requests.exceptions.Timeout:
                    print(f"  ❌ Timeout: {remote_url}")
                    item_synced_to_all = False
                    
                except Exception as e:
                    print(f"  ❌ Error: {e}")
                    item_synced_to_all = False
            
            # Hanya mark synced kalau berhasil ke SEMUA remote VPS
            if item_synced_to_all:
                self.db.mark_synced(item['id'])
                total_success += 1
            else:
                total_failed += 1
        
        print(f"\n📊 Summary: ✅ {total_success} | ❌ {total_failed}")
        return total_failed == 0
    
    def receive_from_remote(self, data):
        """Terima data dari VPS remote"""
        try:
            barang_id = data.get('id')
            nama = data.get('nama')
            stok = data.get('stok')
            
            if not all([barang_id, nama, stok is not None]):
                return False, "Missing required fields"
            
            success = self.db.upsert_barang(barang_id, nama, stok)
            
            if success:
                return True, f"Data synced: {nama}"
            else:
                return False, "Failed to save data"
                
        except Exception as e:
            print(f"❌ Error receiving: {e}")
            return False, str(e)
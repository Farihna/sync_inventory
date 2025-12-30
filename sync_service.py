import requests
from datetime import datetime
from database import Database
from config import Config

class SyncService:
    def __init__(self):
        self.db = Database()
        self.remote_url = Config.REMOTE_VPS_URL
    
    def sync_to_remote(self):
        """
        Kirim data yang belum sync ke VPS remote
        """
        # Ambil data yang belum di-sync
        unsynced = self.db.get_unsynced_barang()
        
        if not unsynced:
            print("✅ No data to sync (all data already synced)")
            return True
        
        print(f"\n📤 Syncing {len(unsynced)} items to remote VPS...")
        print(f"🌐 Remote URL: {self.remote_url}")
        
        success_count = 0
        failed_count = 0
        
        for item in unsynced:
            try:
                # Siapkan data untuk dikirim
                payload = {
                    'id': item['id'],
                    'nama': item['nama'],
                    'stok': item['stok'],
                    'updated_at': item['updated_at']
                }
                
                print(f"  📦 Syncing: {item['nama']} (ID: {item['id']})")
                
                # Kirim POST request ke VPS remote
                response = requests.post(
                    f"{self.remote_url}/api/sync/receive",
                    json=payload,
                    timeout=5
                )
                
                if response.status_code == 200:
                    # Tandai sebagai sudah sync
                    self.db.mark_synced(item['id'])
                    print(f"  ✅ Synced: {item['nama']}")
                    success_count += 1
                else:
                    print(f"  ⚠️  Failed to sync {item['nama']}: HTTP {response.status_code}")
                    print(f"     Response: {response.text}")
                    failed_count += 1
                    
            except requests.exceptions.ConnectionError:
                print(f"  ❌ Connection error: Cannot reach remote VPS")
                print(f"     Make sure {self.remote_url} is accessible")
                failed_count += 1
                
            except requests.exceptions.Timeout:
                print(f"  ❌ Timeout: Remote VPS took too long to respond")
                failed_count += 1
                
            except Exception as e:
                print(f"  ❌ Error syncing {item['nama']}: {e}")
                failed_count += 1
        
        # Summary
        print(f"\n📊 Sync Summary:")
        print(f"   ✅ Success: {success_count}")
        print(f"   ❌ Failed:  {failed_count}")
        print(f"   📦 Total:   {len(unsynced)}")
        
        return failed_count == 0
    
    def receive_from_remote(self, data):
        """
        Terima data dari VPS remote (dipanggil dari API endpoint)
        """
        try:
            barang_id = data.get('id')
            nama = data.get('nama')
            stok = data.get('stok')
            
            if not all([barang_id, nama, stok is not None]):
                return False, "Missing required fields"
            
            # Simpan/update data
            success = self.db.upsert_barang(barang_id, nama, stok)
            
            if success:
                return True, f"Data synced: {nama}"
            else:
                return False, "Failed to save data"
                
        except Exception as e:
            print(f"❌ Error receiving from remote: {e}")
            return False, str(e)

# Test sync service
if __name__ == "__main__":
    print("=== Testing Sync Service ===\n")
    
    sync = SyncService()
    
    # Test sync to remote
    print("Testing sync_to_remote()...")
    sync.sync_to_remote()
    
    print("\n✅ Sync service test completed!")
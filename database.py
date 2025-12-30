import mysql.connector
from mysql.connector import Error
from config import Config

class Database:
    def __init__(self):
        self.connection = None
        self.connect()
        self.create_database()
        self.use_database()
        self.create_table()
    
    def connect(self):
        """Connect to MySQL (tanpa database dulu)"""
        try:
            self.connection = mysql.connector.connect(
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD
            )
            print("✅ Connected to MySQL Server")
        except Error as e:
            print(f"❌ Error connecting to MySQL: {e}")
            raise
    
    def create_database(self):
        """Buat database kalau belum ada"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME}")
            print(f"✅ Database '{Config.DB_NAME}' ready")
        except Error as e:
            print(f"❌ Error creating database: {e}")
            raise
    
    def use_database(self):
        """Gunakan database yang sudah dibuat"""
        try:
            self.connection.database = Config.DB_NAME
            print(f"✅ Using database '{Config.DB_NAME}'")
        except Error as e:
            print(f"❌ Error selecting database: {e}")
            raise
    
    def create_table(self):
        """Buat tabel barang"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS barang (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nama VARCHAR(255) NOT NULL,
                    stok INT NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    synced BOOLEAN DEFAULT FALSE,
                    INDEX idx_nama (nama),
                    INDEX idx_synced (synced)
                )
            """)
            self.connection.commit()
            print("✅ Table 'barang' ready")
        except Error as e:
            print(f"❌ Error creating table: {e}")
            raise
    
    # ========== CRUD OPERATIONS ==========
    
    def get_all_barang(self):
        """Ambil semua barang"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, nama, stok, created_at, updated_at, synced
                FROM barang 
                ORDER BY created_at ASC
            """)
            items = cursor.fetchall()
            for item in items:
                if item['created_at']:
                    item['created_at'] = item['created_at'].isoformat()
                if item['updated_at']:
                    item['updated_at'] = item['updated_at'].isoformat()
            return items
        except Error as e:
            print(f"❌ Error fetching barang: {e}")
            return []
    
    def get_barang(self, barang_id):
        """Ambil satu barang by ID"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM barang WHERE id = %s", (barang_id,))
            item = cursor.fetchone()
            if item:
                if item['created_at']:
                    item['created_at'] = item['created_at'].isoformat()
                if item['updated_at']:
                    item['updated_at'] = item['updated_at'].isoformat()
            return item
        except Error as e:
            print(f"❌ Error fetching barang: {e}")
            return None
    
    def add_barang(self, nama, stok):
        """Tambah barang baru"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO barang (nama, stok, synced) VALUES (%s, %s, FALSE)",
                (nama, stok)
            )
            self.connection.commit()
            barang_id = cursor.lastrowid
            print(f"✅ Added: {nama} ({stok} pcs) - ID: {barang_id}")
            return barang_id
        except Error as e:
            print(f"❌ Error adding barang: {e}")
            return None
    
    def update_barang(self, barang_id, nama, stok):
        """Update barang"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE barang SET nama = %s, stok = %s, synced = FALSE WHERE id = %s",
                (nama, stok, barang_id)
            )
            self.connection.commit()
            success = cursor.rowcount > 0
            if success:
                print(f"✅ Updated: ID {barang_id} -> {nama} ({stok} pcs)")
            return success
        except Error as e:
            print(f"❌ Error updating barang: {e}")
            return False
    
    def delete_barang(self, barang_id):
        """Hapus barang"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM barang WHERE id = %s", (barang_id,))
            self.connection.commit()
            success = cursor.rowcount > 0
            if success:
                print(f"✅ Deleted: ID {barang_id}")
            return success
        except Error as e:
            print(f"❌ Error deleting barang: {e}")
            return False
    
    # ========== SYNC OPERATIONS ==========
    
    def get_unsynced_barang(self):
        """Ambil barang yang belum di-sync"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, nama, stok, updated_at
                FROM barang 
                WHERE synced = FALSE
            """)
            items = cursor.fetchall()
            for item in items:
                if item['updated_at']:
                    item['updated_at'] = item['updated_at'].isoformat()
            return items
        except Error as e:
            print(f"❌ Error fetching unsynced: {e}")
            return []
    
    def mark_synced(self, barang_id):
        """Tandai barang sudah di-sync"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE barang SET synced = TRUE WHERE id = %s",
                (barang_id,)
            )
            self.connection.commit()
        except Error as e:
            print(f"❌ Error marking synced: {e}")
    
    def upsert_barang(self, barang_id, nama, stok):
        """Insert or Update (untuk terima data dari remote)"""
        try:
            cursor = self.connection.cursor()
            # Cek apakah barang sudah ada
            cursor.execute("SELECT id FROM barang WHERE id = %s", (barang_id,))
            exists = cursor.fetchone()
            
            if exists:
                # Update existing
                cursor.execute(
                    "UPDATE barang SET nama = %s, stok = %s, synced = TRUE WHERE id = %s",
                    (nama, stok, barang_id)
                )
                print(f"✅ Synced (updated): {nama}")
            else:
                # Insert new dengan ID spesifik
                cursor.execute(
                    "INSERT INTO barang (id, nama, stok, synced) VALUES (%s, %s, %s, TRUE)",
                    (barang_id, nama, stok)
                )
                print(f"✅ Synced (inserted): {nama}")
            
            self.connection.commit()
            return True
        except Error as e:
            print(f"❌ Error upserting: {e}")
            return False
    
    def close(self):
        """Tutup koneksi"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("❌ MySQL connection closed")

# Test database connection
if __name__ == "__main__":
    print("=== Testing Database Connection ===")
    try:
        db = Database()
        print("\n✅ Database setup successful!")
        print("\nTesting CRUD operations...")
        
        # Test INSERT
        id1 = db.add_barang("Laptop Dell", 5)
        id2 = db.add_barang("Mouse Logitech", 20)
        
        # Test SELECT ALL
        print("\nAll items:")
        items = db.get_all_barang()
        for item in items:
            print(f"  - {item['nama']}: {item['stok']} pcs")
        
        # Test UPDATE
        if id1:
            db.update_barang(id1, "Laptop Dell XPS", 10)
        
        # Test SELECT ONE
        if id1:
            item = db.get_barang(id1)
            print(f"\nUpdated item: {item['nama']} - {item['stok']} pcs")
        
        db.close()
        print("\n✅ All tests passed!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
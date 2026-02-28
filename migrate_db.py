import sqlite3

def migrate():
    conn = sqlite3.connect('bot.db')
    cursor = conn.cursor()
    
    columns_to_add = [
        ('published_at', 'DATETIME'),
        ('last_posted_at', 'DATETIME'),
        ('expires_at', 'DATETIME')
    ]
    
    for col_name, col_type in columns_to_add:
        try:
            print(f"Adding column {col_name}...")
            cursor.execute(f"ALTER TABLE ads ADD COLUMN {col_name} {col_type}")
            print(f"Successfully added {col_name}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"Column {col_name} already exists.")
            else:
                print(f"Error adding {col_name}: {e}")
                
    conn.commit()
    conn.close()
    print("Migration finished!")

if __name__ == "__main__":
    migrate()

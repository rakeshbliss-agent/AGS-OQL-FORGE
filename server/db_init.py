"""
Database initialization script - loads CSV data into SQLite
"""

import pandas as pd
import sqlite3
from sqlalchemy import create_engine, text
from models import DATABASE_URL, Base, Persona, Offer, Playbook, Evidence, CaseAbstract
import os
from typing import List, Optional

class DatabaseInitializer:
    def __init__(self, db_url: str = DATABASE_URL):
        self.engine = create_engine(db_url)
        self.db_file_path = db_url.replace("sqlite:///./", "")
        
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(self.engine)
        print("Tables created successfully")
        
    def load_csv_data(self, data_dir: str = "../data"):
        """Load all CSV files into the database"""
        csv_files = [
            ("personas.csv", Persona),
            ("offers.csv", Offer), 
            ("playbooks.csv", Playbook),
            ("evidence.csv", Evidence),
            ("case_abstracts.csv", CaseAbstract)
        ]
        
        for file_name, model_class in csv_files:
            file_path = os.path.join(data_dir, file_name)
            if os.path.exists(file_path):
                try:
                    self._load_single_csv(file_path, model_class, file_name)
                    print(f"✅ Loaded {file_name}")
                except Exception as e:
                    print(f"❌ Error loading {file_name}: {e}")
                    # Validate required columns exist
                    self._validate_csv_headers(file_path, file_name)
            else:
                print(f"⚠️  Missing file: {file_path}")
    
    def _validate_csv_headers(self, file_path: str, file_name: str):
        """Validate CSV headers match expected schema"""
        try:
            df = pd.read_csv(file_path)
            headers = df.columns.tolist()
            
            required_headers = {
                "personas.csv": ["division", "it_or_business", "value_chain", "persona_type", "role_id", "role_name"],
                "offers.csv": ["offer_id", "value_chain", "practice", "offer_name", "definition", "target_roles_pipe", "it_or_business"],
                "playbooks.csv": ["offer_id", "pains_pipe", "outcomes_pipe", "buying_triggers_pip", "discovery_qs_pipe", "risks_pipe", "counters_pipe", "plan_build_run"],
                "evidence.csv": ["evidence_id", "offer_id", "type", "ref", "title", "client_safe"],
                "case_abstracts.csv": ["case_id", "title_safe", "abstract_safe", "tags_pipe"]
            }
            
            if file_name in required_headers:
                required = required_headers[file_name]
                missing = [h for h in required if h not in headers]
                if missing:
                    print(f"❌ Missing columns in {file_name}: {missing}")
                    print(f"Expected: {required}")
                    print(f"Found: {headers}")
                    return False
        except Exception as e:
            print(f"❌ Error validating {file_name}: {e}")
            return False
        return True
        
    def _load_single_csv(self, file_path: str, model_class, file_name: str):
        """Load a single CSV file"""
        df = pd.read_csv(file_path)
        
        # Clean data
        df = df.fillna("")
        
        # Special handling for different data types
        if file_name == "evidence.csv":
            df["client_safe"] = df["client_safe"].astype(bool)
        
        # Insert data
        df.to_sql(
            model_class.__tablename__, 
            self.engine, 
            if_exists="replace", 
            index=False,
            method="multi"
        )
        
    def check_data_loaded(self) -> bool:
        """Verify data is loaded properly"""
        try:
            with self.engine.connect() as conn:
                tables = ["personas", "offers", "playbooks", "evidence", "case_abstracts"]
                for table in tables:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    print(f"  {table}: {count} rows")
                return True
        except Exception as e:
            print(f"❌ Error checking data: {e}")
            return False

def initialize_database(data_dir: str = "../data"):
    """Main initialization function"""
    print("🚀 Initializing OQL Forge Database...")
    
    initializer = DatabaseInitializer()
    initializer.create_tables()
    initializer.load_csv_data(data_dir)
    
    print("\n📊 Data Summary:")
    initializer.check_data_loaded()
    
    print("\n✅ Database initialization complete!")

if __name__ == "__main__":
    initialize_database()

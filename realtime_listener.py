"""
Supabase Realtime Listener for Artifacts Table
===============================================
Working implementation using polling method (Python's realtime is limited).

Prerequisites:
    pip install supabase python-dotenv

Environment Variables (.env):
    SUPABASE_URL=your-supabase-url
    SUPABASE_KEY=your-supabase-key
"""

import os
import time
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Initialize Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env file")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# =============================================================================
# EVENT HANDLER
# =============================================================================

def handle_insert_event(payload):
    """
    Handler for INSERT events - prints formatted output.
    
    Args:
        payload: Dictionary containing the new artifact data
    """
    print("\n" + "=" * 70)
    print("🔔 NEW ARTIFACT DETECTED!")
    print("=" * 70)
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📝 Event Type: INSERT")
    print(f"📊 Table: artifacts")
    print(f"\n📄 New Record Details:")
    print("-" * 70)
    
    # Display artifact details
    print(f"   🆔 ID: {payload.get('id', 'N/A')}")
    print(f"   📌 Title: {payload.get('title', 'N/A')}")
    print(f"   📂 Type: {payload.get('type', 'N/A')}")
    print(f"   📋 Format: {payload.get('format', 'N/A')}")
    print(f"   🕐 Created At: {payload.get('created_at', 'N/A')}")
    
    # Display content if available
    content = payload.get('content', {})
    if content and isinstance(content, dict):
        print(f"\n   📊 Content:")
        chart_type = content.get('chart_type', 'N/A')
        print(f"      Chart Type: {chart_type}")
        
        data = content.get('data', {})
        if data:
            print(f"      Data X: {data.get('x', [])}")
            print(f"      Data Y: {data.get('y', [])}")
    
    print("=" * 70)
    print()


# =============================================================================
# POLLING-BASED REALTIME LISTENER
# =============================================================================

class RealtimeListener:
    """
    Polls Supabase database for new INSERT events.
    This works reliably in Python unlike the native realtime API.
    """
    
    def __init__(self, table_name: str = "artifacts", poll_interval: int = 3):
        self.table_name = table_name
        self.poll_interval = poll_interval
        self.last_check_time = datetime.now()
        self.seen_ids = set()
        
    def start(self):
        """Start listening for new inserts."""
        
        print("=" * 70)
        print("🎧 REALTIME LISTENER STARTING (Polling Mode)")
        print("=" * 70)
        print(f"📡 Connected to: {SUPABASE_URL[:40]}...")
        print(f"📋 Watching table: {self.table_name}")
        print(f"🔍 Events: INSERT")
        print(f"⏱️  Poll interval: {self.poll_interval} seconds")
        print("=" * 70)
        print("\n✅ Listener is ACTIVE and monitoring for new artifacts...")
        print("⏳ Waiting for INSERT events... (Press Ctrl+C to stop)\n")
        
        # Load existing IDs to avoid showing old records
        self._load_existing_ids()
        
        try:
            while True:
                self._check_for_new_inserts()
                time.sleep(self.poll_interval)
                
        except KeyboardInterrupt:
            print("\n\n" + "=" * 70)
            print("⚠️  LISTENER STOPPED BY USER")
            print("=" * 70)
            
    def _load_existing_ids(self):
        """Load existing artifact IDs to avoid false positives."""
        try:
            response = supabase.table(self.table_name)\
                .select('id')\
                .execute()
            
            self.seen_ids = {record['id'] for record in response.data}
            print(f"📌 Loaded {len(self.seen_ids)} existing artifacts (will only show new ones)")
            
        except Exception as e:
            print(f"⚠️  Warning: Could not load existing IDs: {e}")
            
    def _check_for_new_inserts(self):
        """Check database for new records."""
        try:
            # Query for records created since last check
            response = supabase.table(self.table_name)\
                .select('*')\
                .gte('created_at', self.last_check_time.isoformat())\
                .order('created_at', desc=False)\
                .execute()
            
            # Process new records
            for record in response.data:
                record_id = record['id']
                
                # Only process if we haven't seen this ID before
                if record_id not in self.seen_ids:
                    self.seen_ids.add(record_id)
                    handle_insert_event(record)
            
            # Update last check time
            self.last_check_time = datetime.now()
            
        except Exception as e:
            print(f"❌ Error checking for new records: {e}")


# =============================================================================
# TEST FUNCTIONS
# =============================================================================

def insert_test_artifact():
    """
    Insert a test artifact to trigger the listener.
    Run this in a SEPARATE terminal while the listener is running.
    """
    
    print("\n" + "=" * 70)
    print("🧪 INSERTING TEST ARTIFACT")
    print("=" * 70)
    
    timestamp = datetime.now().strftime('%H:%M:%S')
    
    test_data = {
        "title": f"Test Chart {timestamp}",
        "type": "visualization",
        "format": "line_chart",
        "content": {
            "chart_type": "line",
            "data": {
                "x": ["Q1", "Q2", "Q3", "Q4"],
                "y": [100, 150, 120, 200]
            },
            "metadata": {
                "test": True,
                "generated_at": datetime.now().isoformat()
            }
        }
    }
    
    try:
        print("⏳ Inserting into Supabase...")
        response = supabase.table("artifacts").insert(test_data).execute()
        
        if response.data:
            artifact = response.data[0]
            print(f"✅ Test artifact inserted successfully!")
            print(f"   🆔 ID: {artifact['id']}")
            print(f"   📌 Title: {artifact['title']}")
            print(f"\n💡 The listener (if running) should detect this INSERT event!")
        else:
            print("❌ No data returned from insert")
            
    except Exception as e:
        print(f"❌ Error inserting test artifact: {e}")
        print("\nTroubleshooting:")
        print("1. Check your .env file has correct credentials")
        print("2. Verify RLS policies allow INSERT on artifacts table")
        print("3. Ensure the artifacts table exists")
    
    print("=" * 70)


def show_recent_artifacts(limit: int = 5):
    """Show recently created artifacts."""
    
    print("\n" + "=" * 70)
    print(f"📋 RECENT ARTIFACTS (Last {limit})")
    print("=" * 70)
    
    try:
        response = supabase.table("artifacts")\
            .select('id, title, type, format, created_at')\
            .order('created_at', desc=True)\
            .limit(limit)\
            .execute()
        
        if response.data:
            for i, artifact in enumerate(response.data, 1):
                print(f"\n{i}. {artifact['title']}")
                print(f"   ID: {artifact['id']}")
                print(f"   Type: {artifact['type']} | Format: {artifact['format']}")
                print(f"   Created: {artifact['created_at']}")
        else:
            print("No artifacts found.")
            
    except Exception as e:
        print(f"❌ Error fetching artifacts: {e}")
    
    print("=" * 70)


# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == "__main__":
    import sys
    
    print("\n" + "=" * 70)
    print("📊 SUPABASE REALTIME LISTENER FOR ARTIFACTS")
    print("=" * 70)
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "listen":
            # Start listener
            listener = RealtimeListener(table_name="artifacts", poll_interval=3)
            listener.start()
            
        elif command == "test":
            # Insert test artifact
            insert_test_artifact()
            
        elif command == "recent":
            # Show recent artifacts
            show_recent_artifacts(limit=10)
            
        elif command == "demo":
            # Full demo: show usage
            print("\n📖 USAGE EXAMPLES:")
            print("-" * 70)
            print("\n1️⃣  Start the listener (Terminal 1):")
            print("   python realtime_listener.py listen")
            print("\n2️⃣  Insert test artifact (Terminal 2):")
            print("   python realtime_listener.py test")
            print("\n3️⃣  View recent artifacts:")
            print("   python realtime_listener.py recent")
            print("\n" + "=" * 70)
            
        else:
            print(f"\n❌ Unknown command: {command}")
            print("\nAvailable commands:")
            print("  listen  - Start the realtime listener")
            print("  test    - Insert a test artifact")
            print("  recent  - Show recent artifacts")
            print("  demo    - Show usage examples")
            print("\nExample: python realtime_listener.py listen")
            
    else:
        # Default: Start listener
        print("\n💡 Starting listener by default...")
        print("   Run 'python realtime_listener.py demo' for usage help")
        print()
        
        listener = RealtimeListener(table_name="artifacts", poll_interval=3)
        listener.start()
"""
Supabase Artifacts Python SDK Walkthrough
==========================================
Complete guide for managing artifacts and versions using Supabase Python SDK.

Prerequisites:
    pip install supabase

Setup:
    Set environment variables or replace with your actual credentials:
    - SUPABASE_URL: Your Supabase project URL
    - SUPABASE_KEY: Your Supabase anon/service key
"""

import os
from supabase import create_client, Client
from datetime import datetime
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# =============================================================================
# 1. INITIALIZE SUPABASE CLIENT
# =============================================================================

load_dotenv()
# Replace these with your actual Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# =============================================================================
# 2. CREATE ARTIFACTS
# =============================================================================

def create_artifact(
    title: str,
    artifact_type: str,
    format: str,
    content: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create a new artifact.
    
    Args:
        title: Artifact title
        artifact_type: Type of artifact (e.g., 'code', 'document', 'visualization')
        format: Format specification (e.g., 'python', 'markdown', 'react')
        content: JSON content of the artifact
    
    Returns:
        Created artifact record
    """
    data = {
        "title": title,
        "type": artifact_type,
        "format": format,
        "content": content
    }
    
    response = supabase.table("artifacts").insert(data).execute()
    return response.data[0]


# Example: Create a code artifact
new_artifact = create_artifact(
    title="Data Processing Script",
    artifact_type="code",
    format="python",
    content={
        "code": "def process_data(df): return df.dropna()",
        "description": "Simple data cleaning function",
        "dependencies": ["pandas"]
    }
)

print(f"Created artifact: {new_artifact['id']}")
print(f"Title: {new_artifact['title']}")

# =============================================================================
# 3. CREATE ARTIFACT VERSIONS
# =============================================================================

def create_artifact_version(
    artifact_id: str,
    version_number: int,
    content: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create a new version of an existing artifact.
    
    Args:
        artifact_id: UUID of the parent artifact
        version_number: Version number (e.g., 1, 2, 3)
        content: Updated JSON content
    
    Returns:
        Created version record
    """
    data = {
        "artifact_id": artifact_id,
        "version_number": version_number,
        "content": content
    }
    
    response = supabase.table("artifact_versions").insert(data).execute()
    return response.data[0]


# Example: Create version 2 of the artifact
artifact_id = new_artifact['id']

version_2 = create_artifact_version(
    artifact_id=artifact_id,
    version_number=2,
    content={
        "code": "def process_data(df): return df.dropna().reset_index(drop=True)",
        "description": "Enhanced data cleaning with index reset",
        "dependencies": ["pandas"],
        "changelog": "Added index reset after dropping nulls"
    }
)

print(f"\nCreated version: {version_2['version_number']}")

# =============================================================================
# 4. QUERY ARTIFACTS
# =============================================================================

def get_artifact_by_id(artifact_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single artifact by ID."""
    response = supabase.table("artifacts").select("*").eq("id", artifact_id).execute()
    return response.data[0] if response.data else None


def get_all_artifacts() -> List[Dict[str, Any]]:
    """Fetch all artifacts."""
    response = supabase.table("artifacts").select("*").order("created_at", desc=True).execute()
    return response.data


def get_artifacts_by_type(artifact_type: str) -> List[Dict[str, Any]]:
    """Fetch artifacts filtered by type."""
    response = supabase.table("artifacts").select("*").eq("type", artifact_type).execute()
    return response.data


def search_artifacts_by_title(search_term: str) -> List[Dict[str, Any]]:
    """Search artifacts by title (case-insensitive)."""
    response = supabase.table("artifacts").select("*").ilike("title", f"%{search_term}%").execute()
    return response.data


# Example queries
print("\n=== Query Examples ===")

# Get specific artifact
artifact = get_artifact_by_id(artifact_id)
print(f"Artifact: {artifact['title']}")

# Get all code artifacts
code_artifacts = get_artifacts_by_type("code")
print(f"Found {len(code_artifacts)} code artifacts")

# Search by title
results = search_artifacts_by_title("Data")
print(f"Found {len(results)} artifacts matching 'Data'")

# =============================================================================
# 5. QUERY ARTIFACT VERSIONS
# =============================================================================

def get_artifact_versions(artifact_id: str) -> List[Dict[str, Any]]:
    """Get all versions of an artifact, ordered by version number."""
    response = (
        supabase.table("artifact_versions")
        .select("*")
        .eq("artifact_id", artifact_id)
        .order("version_number", desc=False)
        .execute()
    )
    return response.data


def get_latest_version(artifact_id: str) -> Optional[Dict[str, Any]]:
    """Get the latest version of an artifact."""
    response = (
        supabase.table("artifact_versions")
        .select("*")
        .eq("artifact_id", artifact_id)
        .order("version_number", desc=True)
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


def get_specific_version(artifact_id: str, version_number: int) -> Optional[Dict[str, Any]]:
    """Get a specific version of an artifact."""
    response = (
        supabase.table("artifact_versions")
        .select("*")
        .eq("artifact_id", artifact_id)
        .eq("version_number", version_number)
        .execute()
    )
    return response.data[0] if response.data else None


# Example version queries
print("\n=== Version Queries ===")

all_versions = get_artifact_versions(artifact_id)
print(f"Total versions: {len(all_versions)}")

latest = get_latest_version(artifact_id)
print(f"Latest version: {latest['version_number']}")

# =============================================================================
# 6. UPDATE ARTIFACTS
# =============================================================================

def update_artifact(artifact_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update an artifact's metadata (not content - use versions for that).
    
    Args:
        artifact_id: UUID of the artifact
        updates: Dictionary of fields to update (e.g., {"title": "New Title"})
    
    Returns:
        Updated artifact record
    """
    response = (
        supabase.table("artifacts")
        .update(updates)
        .eq("id", artifact_id)
        .execute()
    )
    return response.data[0]


# Example: Update artifact title
updated = update_artifact(
    artifact_id=artifact_id,
    updates={"title": "Advanced Data Processing Script"}
)
print(f"\nUpdated title to: {updated['title']}")

# =============================================================================
# 7. DELETE OPERATIONS
# =============================================================================

def delete_artifact_version(version_id: str) -> None:
    """Delete a specific version."""
    supabase.table("artifact_versions").delete().eq("id", version_id).execute()


def delete_artifact(artifact_id: str) -> None:
    """
    Delete an artifact and all its versions.
    Note: Make sure to set up CASCADE on foreign keys or delete versions first.
    """
    # Delete versions first
    supabase.table("artifact_versions").delete().eq("artifact_id", artifact_id).execute()
    # Then delete artifact
    supabase.table("artifacts").delete().eq("id", artifact_id).execute()


# =============================================================================
# 8. ADVANCED QUERIES WITH JOINS
# =============================================================================

def get_artifact_with_versions(artifact_id: str) -> Dict[str, Any]:
    """
    Get an artifact with all its versions in a single query.
    Uses Supabase's foreign key relationships.
    """
    response = (
        supabase.table("artifacts")
        .select("*, artifact_versions(*)")
        .eq("id", artifact_id)
        .execute()
    )
    return response.data[0] if response.data else None


def get_all_artifacts_with_latest_version() -> List[Dict[str, Any]]:
    """
    Get all artifacts with their latest version.
    Note: This requires multiple queries or a database view for optimal performance.
    """
    artifacts = get_all_artifacts()
    
    for artifact in artifacts:
        latest_version = get_latest_version(artifact['id'])
        artifact['latest_version'] = latest_version
    
    return artifacts


# Example: Get artifact with all versions
print("\n=== Advanced Query ===")
full_artifact = get_artifact_with_versions(artifact_id)
print(f"Artifact: {full_artifact['title']}")
print(f"Versions: {len(full_artifact.get('artifact_versions', []))}")

# =============================================================================
# 9. PAGINATION
# =============================================================================

def get_artifacts_paginated(page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    """
    Get paginated artifacts.
    
    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
    
    Returns:
        Dictionary with 'data' and 'count'
    """
    start = (page - 1) * page_size
    end = start + page_size - 1
    
    response = (
        supabase.table("artifacts")
        .select("*", count="exact")
        .range(start, end)
        .order("created_at", desc=True)
        .execute()
    )
    
    return {
        "data": response.data,
        "count": response.count,
        "page": page,
        "page_size": page_size,
        "total_pages": (response.count + page_size - 1) // page_size
    }


# Example pagination
paginated_result = get_artifacts_paginated(page=1, page_size=5)
print(f"\n=== Pagination ===")
print(f"Page 1 of {paginated_result['total_pages']}")
print(f"Showing {len(paginated_result['data'])} of {paginated_result['count']} artifacts")

# =============================================================================
# 10. ERROR HANDLING
# =============================================================================

from supabase.lib.client_options import ClientOptions

def safe_create_artifact(title: str, artifact_type: str, format: str, content: Dict) -> Optional[Dict]:
    """Create artifact with error handling."""
    try:
        return create_artifact(title, artifact_type, format, content)
    except Exception as e:
        print(f"Error creating artifact: {e}")
        return None


def safe_query_artifact(artifact_id: str) -> Optional[Dict]:
    """Query artifact with error handling."""
    try:
        return get_artifact_by_id(artifact_id)
    except Exception as e:
        print(f"Error querying artifact: {e}")
        return None


# =============================================================================
# COMPLETE WORKFLOW EXAMPLE
# =============================================================================

def complete_workflow_example():
    """Demonstrates a complete workflow from creation to querying."""
    
    print("\n=== Complete Workflow ===")
    
    # 1. Create artifact
    artifact = create_artifact(
        title="User Authentication Module",
        artifact_type="code",
        format="python",
        content={
            "code": "def authenticate(username, password): pass",
            "description": "Basic authentication"
        }
    )
    print(f"1. Created artifact: {artifact['id']}")
    
    # 2. Create initial version
    v1 = create_artifact_version(
        artifact_id=artifact['id'],
        version_number=1,
        content=artifact['content']
    )
    print(f"2. Created version 1")
    
    # 3. Update with new version
    v2 = create_artifact_version(
        artifact_id=artifact['id'],
        version_number=2,
        content={
            "code": "def authenticate(username, password): return check_credentials(username, password)",
            "description": "Added credential checking"
        }
    )
    print(f"3. Created version 2")
    
    # 4. Query versions
    versions = get_artifact_versions(artifact['id'])
    print(f"4. Retrieved {len(versions)} versions")
    
    # 5. Get latest
    latest = get_latest_version(artifact['id'])
    print(f"5. Latest version: {latest['version_number']}")
    
    # 6. Update metadata
    update_artifact(artifact['id'], {"title": "Enhanced User Authentication"})
    print(f"6. Updated artifact title")
    
    return artifact['id']


# Run the example
example_artifact_id = complete_workflow_example()

print("\n✅ Walkthrough complete! You now know how to:")
print("   - Create artifacts and versions")
print("   - Query and filter data")
print("   - Update records")
print("   - Handle pagination")
print("   - Join related data")
print("   - Implement error handling")
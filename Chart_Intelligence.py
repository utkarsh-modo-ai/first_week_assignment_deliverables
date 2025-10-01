"""
Simple Line Chart Generator with Supabase Storage
==================================================
Generates line charts from data and stores configuration in Supabase.
No LLM required - uses pre-built chart generation function.

Prerequisites:
    pip install matplotlib python-dotenv supabase

Environment Variables (.env):
    SUPABASE_URL=your-supabase-url
    SUPABASE_KEY=your-supabase-key
"""

import os
import base64
from io import BytesIO
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend

from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Initialize Supabase client
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

# =============================================================================
# SIMPLE CHART GENERATOR (Pre-built Function)
# =============================================================================

def generate_line_chart(
    x: list,
    y: list,
    title: str = "Chart",
    xlabel: str = "X",
    ylabel: str = "Y",
    output_path: str = None
) -> tuple[str, str]:
    """
    Generate a simple line chart (pre-built function).
    
    Args:
        x: List of x-axis values (e.g., ["Q1", "Q2", "Q3", "Q4"])
        y: List of y-axis values (e.g., [100, 150, 120, 200])
        title: Chart title
        xlabel: X-axis label
        ylabel: Y-axis label
        output_path: Path to save chart (optional)
    
    Returns:
        Tuple of (file_path, base64_encoded_image)
    """
    
    # Create figure
    plt.figure(figsize=(10, 6))
    
    # Plot line chart
    plt.plot(x, y, marker="o", linewidth=2, markersize=8, color='steelblue')
    
    # Set labels and title
    plt.title(title, fontsize=14, fontweight='bold')
    plt.xlabel(xlabel, fontsize=12)
    plt.ylabel(ylabel, fontsize=12)
    plt.grid(alpha=0.3)
    
    plt.tight_layout()
    
    # Generate output path if not provided
    if not output_path:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = f"chart_{timestamp}.png"
    
    # Save to file
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    
    # Convert to base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode()
    
    plt.close()
    
    return output_path, image_base64


# =============================================================================
# SUPABASE STORAGE
# =============================================================================

def save_chart_to_supabase(
    x: list,
    y: list,
    title: str,
    chart_path: str,
    image_base64: str
) -> Dict[str, Any]:
    """
    Save chart configuration to Supabase as an artifact.
    
    Args:
        x: X-axis data
        y: Y-axis data
        title: Chart title
        chart_path: Path to saved chart image
        image_base64: Base64 encoded image
    
    Returns:
        Created artifact record
    """
    
    # Create artifact
    artifact_data = {
        "title": title,
        "type": "visualization",
        "format": "line_chart",
        "content": {
            "chart_type": "line",
            "data": {
                "x": x,
                "y": y
            },
            "config": {
                "title": title,
                "xlabel": "Period",
                "ylabel": "Value"
            },
            "chart_path": chart_path,
            "metadata": {
                "generated_at": datetime.now().isoformat()
            }
        }
    }
    
    response = supabase.table("artifacts").insert(artifact_data).execute()
    artifact = response.data[0]
    
    # Create version 1
    version_data = {
        "artifact_id": artifact['id'],
        "version_number": 1,
        "content": artifact['content']
    }
    
    supabase.table("artifact_versions").insert(version_data).execute()
    
    print(f"✓ Saved to Supabase - Artifact ID: {artifact['id']}")
    
    return artifact


# =============================================================================
# MAIN WORKFLOW (Simplified)
# =============================================================================

def create_and_store_chart(
    x: list,
    y: list,
    title: str,
    output_dir: str = "charts"
) -> Dict[str, Any]:
    """
    Simple workflow: Generate chart → Store in Supabase
    
    Args:
        x: X-axis data
        y: Y-axis data
        title: Chart title
        output_dir: Directory to save charts
    
    Returns:
        Dictionary with results
    """
    
    print("=" * 60)
    print(f"📊 Generating Line Chart: {title}")
    print("=" * 60)
    
    # Create output directory
    Path(output_dir).mkdir(exist_ok=True)
    
    # Step 1: Generate Chart
    print("\n[1/2] Generating line chart...")
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_path = os.path.join(output_dir, f"chart_{timestamp}.png")
    
    chart_path, image_base64 = generate_line_chart(
        x=x,
        y=y,
        title=title,
        xlabel="Period",
        ylabel="Value",
        output_path=output_path
    )
    
    print(f"✓ Chart saved to: {chart_path}")
    
    # Step 2: Save to Supabase
    print("\n[2/2] Saving to Supabase...")
    artifact = save_chart_to_supabase(x, y, title, chart_path, image_base64)
    
    print("\n✅ Complete!")
    print("=" * 60)
    
    return {
        "artifact_id": artifact['id'],
        "chart_path": chart_path,
        "title": title,
        "data": {"x": x, "y": y},
        "supabase_record": artifact
    }


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    
    # Example 1: Q1-Q4 Sales Data (From Assignment)
    print("\n📊 EXAMPLE 1: Q4 Sales Trend")
    print("-" * 60)
    
    x = ["Q1", "Q2", "Q3", "Q4"]
    y = [100, 150, 120, 200]
    
    result1 = create_and_store_chart(
        x=x,
        y=y,
        title="Q4 Sales Trend"
    )
    
    print(f"\n📁 Chart: {result1['chart_path']}")
    print(f"🆔 Artifact ID: {result1['artifact_id']}")
    print(f"📊 Data: X={x}, Y={y}")
    
    # Example 2: Monthly Revenue
    print("\n\n📊 EXAMPLE 2: Monthly Revenue")
    print("-" * 60)
    
    result2 = create_and_store_chart(
        x=["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        y=[1200, 1350, 1500, 1450, 1600, 1750],
        title="Monthly Revenue Growth"
    )
    
    print(f"\n📁 Chart: {result2['chart_path']}")
    print(f"🆔 Artifact ID: {result2['artifact_id']}")
    
    # Example 3: Weekly Performance
    print("\n\n📊 EXAMPLE 3: Weekly Performance")
    print("-" * 60)
    
    result3 = create_and_store_chart(
        x=["Week 1", "Week 2", "Week 3", "Week 4"],
        y=[85, 90, 88, 95],
        title="Weekly Performance Score"
    )
    
    print(f"\n📁 Chart: {result3['chart_path']}")
    print(f"🆔 Artifact ID: {result3['artifact_id']}")
    
    print("\n" + "=" * 60)
    print("✅ All charts generated and stored!")
    print("📂 Charts saved in: ./charts/")
    print("🗄️  Configurations saved in Supabase 'artifacts' table")
    print("=" * 60)
    
    # Display final summary
    print("\n📊 SUMMARY:")
    print("-" * 60)
    print(f"Total charts generated: 3")
    print(f"Chart type: Line chart with markers")
    print(f"Storage: Local PNG files + Supabase JSON config")
    print(f"Supabase table: artifacts + artifact_versions")
    print("-" * 60)
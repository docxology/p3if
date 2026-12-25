# P3IF Basic Usage Tutorial

This tutorial provides a step-by-step introduction to using P3IF for visualizing and analyzing relationships between Properties, Processes, and Perspectives across different domains.

## Prerequisites

Before starting this tutorial, ensure you have:

1. Completed the [Installation Guide](../guides/installation.md)
2. P3IF running locally on your system
3. Basic familiarity with command line interfaces

## Learning Objectives

By the end of this tutorial, you will:

- Understand the core P3IF concepts of Properties, Processes, and Perspectives
- Be able to generate and explore basic visualizations
- Know how to work with domains and relationships
- Understand how to export and share results

## Tutorial Overview

```mermaid
graph LR
    A[Setup] --> B[Load Data]
    B --> C[Explore Visualizations]
    C --> D[Analyze Relationships]
    D --> E[Export Results]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
```

## Step 1: Understanding P3IF Concepts

### The P3IF Framework

P3IF organizes information systems around three dimensions:

```mermaid
graph TD
    subgraph "P3IF Framework"
        P[Properties<br/>What the system has]
        PR[Processes<br/>What the system does]
        PS[Perspectives<br/>How we view the system]
        
        P <--> PR
        PR <--> PS
        PS <--> P
    end
    
    style P fill:#ffcdd2
    style PR fill:#c8e6c9
    style PS fill:#bbdefb
```

- **Properties**: Qualities or characteristics (e.g., Confidentiality, Reliability, Performance)
- **Processes**: Actions or functions (e.g., Authentication, Data Processing, Monitoring)
- **Perspectives**: Viewpoints or contexts (e.g., Technical, Business, Legal, User)

### Domain Representation

Each domain represents a specific field or area of concern:

```mermaid
graph TD
    subgraph "Domain: Cybersecurity"
        P1[Confidentiality]
        P2[Integrity]
        P3[Availability]
        
        PR1[Encryption]
        PR2[Authentication]
        PR3[Monitoring]
        
        PS1[Technical]
        PS2[Compliance]
        PS3[Business]
    end
    
    style P1 fill:#ffcdd2
    style P2 fill:#ffcdd2
    style P3 fill:#ffcdd2
    style PR1 fill:#c8e6c9
    style PR2 fill:#c8e6c9
    style PR3 fill:#c8e6c9
    style PS1 fill:#bbdefb
    style PS2 fill:#bbdefb
    style PS3 fill:#bbdefb
```

## Step 2: Setting Up Your First Analysis

### Start P3IF

```bash
# Navigate to your P3IF directory
cd /path/to/p3if

# Activate virtual environment (if using one)
source venv/bin/activate

# Start the application
python website/run.py
```

### Access the Web Interface

Open your browser and navigate to:
```
http://localhost:5000
```

You should see the P3IF welcome screen.

## Step 3: Working with Sample Data

### Generate Sample Data

Let's create some sample data to explore. The repository ships ready-to-use
domains in `data/domains/` (for example `healthcare.json` and
`artificialintelligence.json`). To build a synthetic in-memory framework:

```python
from p3if.core.framework import P3IFFramework
from p3if.data.synthetic import SyntheticDataGenerator

generator = SyntheticDataGenerator()
framework = P3IFFramework()
domains = generator.get_available_domains()[:2]
generator.generate_multi_domain(
    framework,
    domain_names=domains,
    relationships_per_domain=50,
)
```

### Understanding the Data Structure

The generated data includes:

```mermaid
graph TD
    A[Domain] --> B[Properties]
    A --> C[Processes]
    A --> D[Perspectives]
    A --> E[Relationships]
    
    E --> F[Property-Process]
    E --> G[Process-Perspective]
    E --> H[Perspective-Property]
    E --> I[Cross-Domain]
    
    style A fill:#ffd54f
    style E fill:#81c784
```

## Step 4: Exploring Basic Visualizations

### Generate Your First Visualization

```bash
# Create a multi-domain visualization bundle
python scripts/generate_final_visualizations.py --output-dir outputs/
```

This creates an interactive portal at `outputs/index.html`.

### Understanding the Portal

The portal includes several visualization types:

#### 1. Network View

```mermaid
graph LR
    subgraph "Network Visualization"
        N1((Property)) --- N2((Process))
        N2 --- N3((Perspective))
        N3 --- N1
        N1 --- N4((Property))
        N2 --- N5((Process))
    end
    
    style N1 fill:#ffcdd2
    style N4 fill:#ffcdd2
    style N2 fill:#c8e6c9
    style N5 fill:#c8e6c9
    style N3 fill:#bbdefb
```

**Features:**
- Nodes represent Properties, Processes, and Perspectives
- Edges represent relationships
- Node size indicates importance/centrality
- Edge thickness shows relationship strength

#### 2. Matrix View

Shows relationships in a tabular format:
- Rows: One dimension (e.g., Properties)
- Columns: Another dimension (e.g., Processes)
- Cell values: Relationship strength or presence

#### 3. 3D Cube View

Interactive 3D representation of the P3IF space:
- X-axis: Properties
- Y-axis: Processes
- Z-axis: Perspectives
- Points in space: Specific relationships

### Navigation Tips

1. **Domain Selection**: Use the dropdown to switch between domains
2. **Zoom and Pan**: Mouse wheel to zoom, click and drag to pan
3. **Element Selection**: Click on elements to highlight connected components
4. **Filter Panel**: Use filters to focus on specific relationship types or strengths

## Step 5: Analyzing Relationships

### Understanding Relationship Metrics

Each relationship in P3IF has two key metrics:

```mermaid
graph LR
    A[Relationship] --> B[Strength<br/>0.0 - 1.0]
    A --> C[Confidence<br/>0.0 - 1.0]
    
    B --> D[How strong is<br/>the connection?]
    C --> E[How certain are<br/>we about it?]
    
    style A fill:#fff9c4
    style B fill:#ffcc80
    style C fill:#b39ddb
```

### Identifying Key Patterns

Look for:

1. **High-Strength Relationships**: Strong connections between elements
2. **Central Elements**: Elements with many connections
3. **Clusters**: Groups of highly interconnected elements
4. **Gaps**: Missing relationships that might indicate opportunities

### Example Analysis

In the cybersecurity domain, you might notice:

- Strong relationship between "Confidentiality" (Property) and "Encryption" (Process)
- "Technical Perspective" connects to most security processes
- "Compliance Perspective" primarily connects to documentation processes

## Step 6: Customizing Visualizations

### Adjusting Filters

Use the filter panel to focus your analysis:

```bash
# In the web interface:
# 1. Set minimum relationship strength: 0.7
# 2. Select specific perspectives: Technical, Business
# 3. Choose element types: Properties, Processes
```

### Changing Visualization Parameters

```bash
# Generate visualization with a custom output directory
python scripts/generate_final_visualizations.py \
  --output-dir outputs/custom/
```

### Color Schemes and Themes

Available options:
- `default`: Standard color scheme
- `dark`: Dark background with bright elements
- `high_contrast`: High contrast for accessibility
- `colorblind_friendly`: Optimized for color vision differences

## Step 7: Working with Real Data

### Importing Your Own Data

Create a domain file in JSON format:

```json
{
  "name": "My Custom Domain",
  "description": "Custom domain for my organization",
  "properties": [
    {
      "id": "security",
      "name": "Security",
      "description": "Information security requirements"
    },
    {
      "id": "usability",
      "name": "Usability",
      "description": "User experience requirements"
    }
  ],
  "processes": [
    {
      "id": "design",
      "name": "Design Process",
      "description": "User interface and experience design"
    },
    {
      "id": "testing",
      "name": "Testing Process",
      "description": "Security and usability testing"
    }
  ],
  "perspectives": [
    {
      "id": "developer",
      "name": "Developer Perspective",
      "description": "Development team viewpoint"
    },
    {
      "id": "user",
      "name": "End User Perspective",
      "description": "End user viewpoint"
    }
  ],
  "relationships": [
    {
      "property_id": "security",
      "process_id": "testing",
      "perspective_id": "developer",
      "strength": 0.9,
      "confidence": 0.8
    }
  ]
}
```

### Loading Custom Data

Save your JSON file under `data/domains/` (for example
`data/domains/my_custom_domain.json`). The portal, API, and visualization
scripts discover every domain file in that directory automatically.

```bash
# Generate visualization for all discovered domains, including yours
python scripts/generate_final_visualizations.py --output-dir outputs/
```

## Step 8: Exporting and Sharing Results

### Export Visualization

Visualizations are written as static PNG images and interactive HTML files by
the visualization scripts:

```bash
# Export the complete visualization suite
python scripts/generate_final_visualizations.py --output-dir exports/visualizations
```

### Export Data

```bash
# Export domain data as JSON through the local API
curl -X POST http://localhost:5000/api/v2/export \
  -H "Content-Type: application/json" \
  -d '{"format": "json", "domains": ["healthcare"]}' \
  -o exports/healthcare_data.json

# Export domain relationships as CSV
curl -X POST http://localhost:5000/api/v2/export \
  -H "Content-Type: application/json" \
  -d '{"format": "csv", "domains": ["healthcare"]}' \
  -o exports/healthcare_relationships.json
```

### Generate Reports

```bash
# Convert a committed domain to the interchange format, then analyze it
python -m p3if migrate data/domains/healthcare.json \
  --id healthcare \
  --name "Healthcare" \
  --output exports/healthcare.json
python -m p3if analyze exports/healthcare.json \
  --output exports/healthcare_analysis.json
```

## Step 9: API Usage

### Basic API Calls

If you prefer programmatic access:

```python
import requests

# Get all domains
response = requests.get('http://localhost:5000/api/v2/domains')
domains = response.json()

# Get specific domain details
response = requests.get('http://localhost:5000/api/v2/domains/cybersecurity')
domain_data = response.json()

# Get relationships with filtering
params = {
    'min_strength': 0.7,
    'perspective_id': 'technical'
}
response = requests.get(
    'http://localhost:5000/api/v2/domains/cybersecurity/relationships',
    params=params
)
relationships = response.json()
```

### Creating New Relationships

```python
# Add a new relationship
new_relationship = {
    'property_id': 'confidentiality',
    'process_id': 'encryption',
    'perspective_id': 'technical',
    'strength': 0.95,
    'confidence': 0.9
}

response = requests.post(
    'http://localhost:5000/api/v2/domains/cybersecurity/relationships',
    json=new_relationship
)
```

## Step 10: Troubleshooting Common Issues

### Visualization Not Loading

```bash
# Check if the server is running
curl http://localhost:5000/health

# Check for JavaScript errors in browser console
# Press F12 -> Console tab

# Verify data files exist
ls data/domains/
```

### Performance Issues

```bash
# For large datasets, enable caching
export P3IF_CACHE_ENABLED=true

# Reduce the amount of synthetic data generated in memory
python - <<'PY'
from p3if.core.framework import P3IFFramework
from p3if.data.synthetic import SyntheticDataGenerator

generator = SyntheticDataGenerator()
framework = P3IFFramework()
domains = generator.get_available_domains()[:2]
generator.generate_multi_domain(framework, domain_names=domains, relationships_per_domain=100)
PY
```

### Data Import Errors

```bash
# Validate JSON format
python -m json.tool data/domains/my_domain.json
```

## Next Steps

Congratulations! You've completed the basic P3IF tutorial. You can now:

1. **Explore Advanced Features**: Check out the [Multi-Domain Analysis Tutorial](multi-domain-analysis.md)
2. **Work with Multiple Domains**: See [Multi-Domain Analysis Tutorial](multi-domain-analysis.md)
3. **Customize the Framework**: Read the [Configuration Guide](../guides/configuration.md)
4. **Integrate with Your Systems**: Review the [API Documentation](../api/README.md)

## Summary

In this tutorial, you learned to:

- ✅ Understand P3IF's core concepts (Properties, Processes, Perspectives)
- ✅ Generate and explore basic visualizations
- ✅ Work with sample and custom data
- ✅ Analyze relationships and patterns
- ✅ Export results and generate reports
- ✅ Use the P3IF API programmatically

The P3IF framework provides a powerful way to analyze complex systems by organizing information around Properties, Processes, and Perspectives. As you become more familiar with the tool, you'll discover new ways to apply it to your specific domain and use cases.

## Additional Resources

- [P3IF Core Documentation](../concepts/P3IF.md)
- [Visualization Guide](../visualization/user_guide.md)
- [FAQ](../FAQ.md)
- [Community Examples](../examples/README.md) 
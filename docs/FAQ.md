# P3IF Frequently Asked Questions (FAQ)

This document answers common questions about P3IF (Properties, Processes, and Perspectives Inter-Framework).

## General Questions

### What is P3IF?

P3IF (Properties, Processes, and Perspectives Inter-Framework) is a meta-framework that provides an interoperability layer for integrating multiple information system frameworks. It organizes framework elements into three dimensions:

- **Properties**: System characteristics (e.g., security, usability, performance)
- **Processes**: System functions (e.g., authentication, data processing, monitoring)
- **Perspectives**: Stakeholder viewpoints (e.g., technical, business, legal, user)

### Why was P3IF created?

P3IF addresses the proliferation of information system frameworks that often overlap or conflict. Instead of creating yet another framework, P3IF provides a way to:

- Integrate existing frameworks without replacing them
- Enable cross-domain analysis and comparison
- Support flexible, context-specific framework rendering
- Reduce cognitive overload from framework complexity

### How is P3IF different from other frameworks?

Unlike traditional frameworks that are static and domain-specific, P3IF is:

- **Composable**: Mix and match elements from different frameworks
- **Flexible**: Scale from 1D to n-dimensional representations
- **Interoperable**: Bridge between frameworks and domains
- **Dynamic**: Adapt to specific contexts and requirements

## Technical Questions

### System Requirements

**Minimum Requirements:**
- Python 3.13+
- 4 GB RAM
- 2 GB disk space
- Modern web browser

**Recommended:**
- Python 3.13+
- 8+ GB RAM
- 10 GB disk space
- Multi-core processor

See the [Installation Guide](guides/installation.md) for detailed requirements.

### Installation

### How do I install P3IF?

```bash
# Clone the repository
git clone https://github.com/docxology/p3if.git
cd p3if

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
python website/run.py
```

For detailed instructions, see the [Installation Guide](guides/installation.md).

### What data formats does P3IF support?

P3IF supports multiple data formats:

- **Input**: JSON, CSV, YAML, XML
- **Output**: JSON, CSV, HTML, PNG, SVG, PDF
- **Visualization**: Interactive HTML, static images
- **Export**: Multiple formats for integration

Use the [versioned interchange contract](interchange.md) when another tool needs stable identifiers, explicit dimensional links, and validation of the retained graph.

### How can I compare two versions of the same framework?

Run `p3if compare BEFORE.json AFTER.json`. Give both snapshots the same framework ID and keep element IDs stable across edits. The report separates additions, removals, field changes, and relationship rewires. `p3if analyze SNAPSHOT.json` shows which elements and coordinates the snapshot declares and distinguishes missing scores from reported zeroes. [Reproducible methods](studies/METHODS.md)

### Can I use P3IF with my existing frameworks?

Yes! P3IF is designed to work with existing frameworks. You can:

1. Map your framework elements to P3IF dimensions
2. Import data using our conversion tools
3. Combine multiple frameworks for analysis
4. Export results back to your preferred format

## Usage Questions

### Data Formats

### What data formats does P3IF support?

P3IF supports multiple data formats:

- **Input**: JSON, CSV, YAML, XML
- **Output**: JSON, CSV, HTML, PNG, SVG, PDF
- **Visualization**: Interactive HTML, static images
- **Export**: Multiple formats for integration

### Framework Integration

### Can I use P3IF with my existing frameworks?

Yes! P3IF is designed to work with existing frameworks. You can:

1. Map your framework elements to P3IF dimensions
2. Import data using our conversion tools
3. Combine multiple frameworks for analysis
4. Export results back to your preferred format

### Domain Creation

### How do I create a new domain?

There are several ways to create a domain:

**1. Web Interface:**
- Navigate to `http://localhost:5000`
- Click "Create New Domain"
- Fill in the domain details
- Add properties, processes, and perspectives

**2. API:**
```python
import requests

domain_data = {
    "name": "My Domain",
    "description": "Domain description",
    "properties": [...],
    "processes": [...],
    "perspectives": [...]
}

response = requests.post('http://localhost:5000/api/v2/domains', json=domain_data)
```

**3. Local JSON snapshot**

Use the version 1 example as a starting point for a framework snapshot, or
convert a supported older domain export. [Example snapshot](../examples/interchange/framework-v1.json) ·
[Migration guide](interchange.md#migrate-older-exports)

### Relationship Interpretation

### How do I interpret relationship strength and confidence?

**Strength (0.0 - 1.0):**
- 0.0-0.3: Weak relationship
- 0.4-0.6: Moderate relationship
- 0.7-0.8: Strong relationship
- 0.9-1.0: Very strong relationship

**Confidence (0.0 - 1.0):**
- 0.0-0.3: Low confidence (speculation)
- 0.4-0.6: Medium confidence (some evidence)
- 0.7-0.8: High confidence (strong evidence)
- 0.9-1.0: Very high confidence (validated/proven)

### Visualization Types

### What visualization types are available?

P3IF offers several visualization types:

- **Network Graph**: Shows relationships as node-link diagrams
- **3D Cube**: Interactive 3D representation of the P3IF space
- **Matrix View**: Tabular representation of relationships
- **Heatmap**: Color-coded relationship strengths
- **Tree View**: Hierarchical representation
- **Timeline**: Evolution of relationships over time

### Data Export

### How do I export results?

**Via Web Interface:**
1. Generate your visualization
2. Click "Export" button
3. Choose format (PNG, SVG, PDF, JSON)
4. Download the file

**Via API:**
```bash
curl -X GET "http://localhost:5000/api/v2/domains/mydomain/export?format=json" -o export.json
```

**Via command line**

After installing P3IF, run this from the repository root to write a canonical
copy of a version 1 snapshot. Use your snapshot's path as the input and a new
file as the output.

```sh
uv run --no-sync p3if canonicalize examples/interchange/framework-v1.json --output framework.json
```

[Installation guide](guides/installation.md#install-from-a-local-checkout) ·
[Export from a Python framework](interchange.md#export-and-materialize-native-frameworks)

## Troubleshooting

### Application Issues

### The application won't start

**Check Python version:**
```bash
python --version  # Should be 3.13+
```

**Check dependencies:**
```bash
pip install -r requirements.txt
```

**Check port availability:**
```bash
lsof -i :5000  # See if port 5000 is in use
```

**Check logs:**
```bash
tail -f logs/p3if.log
```

### Visualization Issues

### Visualizations aren't loading

**Check browser console:**
- Press F12 to open developer tools
- Look for JavaScript errors in the Console tab

**Clear browser cache:**
- Hard refresh with Ctrl+F5 (Windows/Linux) or Cmd+Shift+R (Mac)

**Check data format**

If the visualization uses an interchange snapshot, check its schema and
relationship references first. [Validate an interchange snapshot](#importexport-issues)

### Performance Issues

### Performance is slow

**For large datasets:**
```bash
# Enable caching
export P3IF_CACHE_ENABLED=true

# Use PostgreSQL instead of SQLite
export P3IF_DATABASE_TYPE=postgresql
```

**Reduce dataset size**

Try the [small version 1 snapshot](../examples/interchange/framework-v1.json)
as a control. [Validate your snapshot's schema and relationship references](#importexport-issues)
before comparing behavior with a larger input.

**Check system resources:**
```bash
# Monitor memory usage
top -p $(pgrep -f python)

# Check disk space
df -h
```

### Import/Export Issues

**Validate JSON format:**
```bash
python -m json.tool mydomain.json
```

**Check file permissions:**
```bash
ls -la data/domains/
chmod 644 data/domains/mydomain.json
```

**Validate a version 1 interchange snapshot**

Run this from the repository root with your snapshot's path in place of the
example.

```sh
uv run --no-sync p3if validate examples/interchange/framework-v1.json
```

[Interchange schema](../schemas/p3if-interchange-v1.schema.json) ·
[Migration guide](interchange.md#migrate-older-exports)

## Data and Analysis Questions

### Relationship Analysis

### How do I determine relationship strength?

Relationship strength can be determined through:

1. **Expert Judgment**: Subject matter experts rate relationships
2. **Statistical Analysis**: Correlation analysis of quantitative data
3. **Literature Review**: Frequency of co-occurrence in literature
4. **Survey Data**: Stakeholder surveys on relationship importance
5. **Historical Data**: Analysis of past system behaviors

### Multi-Domain Analysis

### Can I analyze multiple domains simultaneously?

Yes! P3IF supports multi-domain analysis:

```bash
# Generate multi-domain visualization
python scripts/generate_final_visualizations.py --domains "cybersecurity,healthcare,finance"

# Compare domains via API
curl "http://localhost:5000/api/v2/cross-domain/relationships?domains=cybersecurity,healthcare"
```

### How do I handle missing data?

**Strategies for missing data:**

1. **Use confidence levels**: Lower confidence for uncertain relationships
2. **Iterative refinement**: Start with partial data, add details over time
3. **Expert consultation**: Fill gaps with subject matter expert input
4. **Default values**: Use framework-provided default relationship strengths
5. **Sensitivity analysis**: Test how missing data affects results

### What's the difference between a framework and a domain?

- **Framework**: A published methodology or standard (e.g., NIST Cybersecurity Framework, ISO 27001)
- **Domain**: A P3IF representation that can include elements from one or more frameworks

A single domain might combine elements from multiple frameworks, or a single framework might be represented as multiple domains.

## Integration Questions

### Tool Integration

### Can I integrate P3IF with other tools?

Yes! P3IF provides several integration options:

**API Integration:**
- RESTful API for programmatic access
- Webhook support for real-time notifications
- Multiple data format support

**Database Integration:**
- Direct database access
- ETL tools support
- Data pipeline integration

**Visualization Integration:**
- Embed visualizations in other applications
- Export to common formats
- Custom visualization development

### Community and Contribution

### How do I contribute to P3IF?

**Ways to contribute:**

1. **Report Issues**: Use GitHub issues for bug reports
2. **Suggest Features**: Submit feature requests and enhancements
3. **Submit Examples**: Contribute domain examples and use cases
4. **Improve Documentation**: Help improve and expand documentation
5. **Code Contributions**: Submit pull requests for code improvements

**Getting Started:**
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

See our [Contributing Guide](contributing.md) for detailed instructions.

### Commercial Support

### Is there commercial support available?

Currently, P3IF is an open-source project maintained by the research community. For commercial support options:

- Contact the development team through GitHub
- Consider consulting services for implementation
- Join the user community for peer support

## Best Practices

### Domain Design Best Practices

1. **Start Simple**: Begin with core elements, expand gradually
2. **Clear Definitions**: Each element should have unambiguous definitions
3. **Consistent Granularity**: Keep elements at similar abstraction levels
4. **Validate Relationships**: Ensure relationships make logical sense
5. **Document Sources**: Track where relationship data comes from

### Analysis Best Practices

1. **Multiple Perspectives**: Always consider multiple stakeholder viewpoints
2. **Iterative Refinement**: Improve models based on feedback and new data
3. **Sensitivity Analysis**: Test how changes affect overall results
4. **Cross-Validation**: Verify findings with multiple data sources
5. **Context Awareness**: Consider the specific context of your analysis

### Visualization Best Practices

1. **Purpose-Driven**: Choose visualizations that serve your analysis goals
2. **Audience-Appropriate**: Match complexity to audience technical level
3. **Interactive Elements**: Enable exploration and discovery
4. **Clear Labeling**: Ensure all elements are clearly labeled
5. **Performance Optimization**: Optimize for datasets you'll actually use

## Getting Help

### Support Resources

### Where can I get more help?

**Documentation:**
- [Getting Started Guide](guides/getting-started.md)
- [API Documentation](api/README.md)
- [Tutorial Collection](tutorials/)
- [Study evidence and protocols](studies/README.md)
- [Release records](releases/README.md)
- [Documentation archive](archive/README.md)

**Community:**
- [GitHub Discussions](https://github.com/docxology/p3if/discussions)
- [GitHub Issues](https://github.com/docxology/p3if/issues)
- User Forum (coming soon)

**Examples and Templates:**
- [Example Repository](examples/)
- [Template Gallery](../website/templates/)
- Case Studies: Not documented in repo — needs owner input

### Bug Reports

### How do I report a bug?

1. **Check existing issues**: Search [GitHub Issues](https://github.com/docxology/p3if/issues)
2. **Gather information**:
   - Operating system and version
   - Python version
   - P3IF version
   - Complete error message
   - Steps to reproduce
3. **Create detailed issue**: Include all relevant information
4. **Provide minimal example**: If possible, create a minimal test case

### Feature Requests

### How do I request a feature?

1. **Check existing requests**: Search [GitHub Issues](https://github.com/docxology/p3if/issues) for similar requests
2. **Describe the use case**: Explain what you're trying to accomplish
3. **Propose solution**: If you have ideas for implementation
4. **Consider alternatives**: Are there existing features that could work?
5. **Submit feature request**: Use the GitHub issue template

---

## Still have questions?

If your question isn't answered here:

1. Search the [documentation](README.md)
2. Check [GitHub Issues](https://github.com/docxology/p3if/issues)
3. Ask in [GitHub Discussions](https://github.com/docxology/p3if/discussions)
4. Contact the development team

We're here to help you succeed with P3IF!

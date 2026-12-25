#!/usr/bin/env python3
"""
Visualization generation routes for P3IF website.
Handles routes for visualization creation and processing.
"""

import os
import sys
import json
import logging
import uuid
import time
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, jsonify, session
)
from website.paths import DOMAINS_ROOT, OUTPUT_ROOT
from website.routes.api.common import canonical_domain_id, load_framework

# Make sure the core module is available
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Import necessary functionality from the visualization module
try:
    from p3if.visualization.static.matrix import MatrixVisualizer
    from p3if.visualization.static.network import NetworkVisualizer
    from p3if.visualization.interactive.interactive import InteractiveVisualizer

    VISUALIZATION_AVAILABLE = True
except ImportError as e:
    logging.error(f"Failed to import from visualization module: {str(e)}")
    VISUALIZATION_AVAILABLE = False

try:
    import importlib.util
    FRAMEWORK_AVAILABLE = bool(importlib.util.find_spec("p3if.core.framework"))
except Exception as e:
    logging.error(f"Failed to import P3IFFramework: {str(e)}")
    FRAMEWORK_AVAILABLE = False

# Create blueprint
viz_generate_bp = Blueprint('viz_generate_bp', __name__)

# Define the output directory for visualizations
OUTPUT_DIR = OUTPUT_ROOT

def get_available_domains():
    """Get list of available domains from the data directory."""
    domain_dir = DOMAINS_ROOT
    domains = []
    
    if domain_dir.exists():
        # Try to load index.json first
        index_path = domain_dir / 'index.json'
        if index_path.exists():
            try:
                with open(index_path, 'r') as f:
                    domains_data = json.load(f)
                    # Process index data
                    for domain in domains_data.get('domains', []):
                        domains.append({
                            'id': domain.get('id'),
                            'name': domain.get('name'),
                            'description': domain.get('description', ''),
                            'pattern_count': domain.get('pattern_count', 0)
                        })
                return domains
            except json.JSONDecodeError:
                logging.error(f"Failed to parse {index_path}")
        
        # Fall back to reading individual domain files
        for file_path in domain_dir.glob('*.json'):
            if file_path.name == 'index.json':
                continue
                
            try:
                with open(file_path, 'r') as f:
                    domain_data = json.load(f)
                    pattern_count = len(domain_data.get('patterns', []))
                    domains.append({
                        'id': file_path.stem,
                        'name': domain_data.get('name', file_path.stem),
                        'description': domain_data.get('description', ''),
                        'pattern_count': pattern_count
                    })
            except json.JSONDecodeError:
                logging.error(f"Failed to parse {file_path}")
                continue
    
    # Sort domains by name
    domains.sort(key=lambda x: x['name'])
    return domains

def get_recent_visualizations(limit=5):
    """Get list of recently generated visualizations."""
    if not OUTPUT_DIR.exists():
        return []
    
    visualizations = []
    viz_dirs = [d for d in OUTPUT_DIR.iterdir() if d.is_dir()]
    
    # Sort by modification time (most recent first)
    viz_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    for viz_dir in viz_dirs[:limit]:
        # Try to load metadata
        meta_path = viz_dir / 'metadata.json'
        if meta_path.exists():
            try:
                with open(meta_path, 'r') as f:
                    meta = json.load(f)
                
                visualizations.append({
                    'id': viz_dir.name,
                    'title': meta.get('title', viz_dir.name),
                    'description': meta.get('description', ''),
                    'type': meta.get('visualization_type', 'Unknown'),
                    'domains': meta.get('domains', []),
                    'date': datetime.fromtimestamp(meta.get('created_at', 0)).strftime('%Y-%m-%d')
                })
            except (json.JSONDecodeError, KeyError) as e:
                logging.error(f"Failed to parse metadata for {viz_dir.name}: {e}")
                # Fallback to basic info
                visualizations.append({
                    'id': viz_dir.name,
                    'title': viz_dir.name,
                    'description': 'Visualization output',
                    'type': 'Unknown',
                    'domains': [],
                    'date': datetime.fromtimestamp(viz_dir.stat().st_mtime).strftime('%Y-%m-%d')
                })
    
    return visualizations

@viz_generate_bp.route('/generate', methods=['GET'])
def show_generate_form():
    """Display form for generating visualizations."""
    available_domains = get_available_domains()
    recent_visualizations = get_recent_visualizations()
    
    # Get query parameters for preselecting domains
    preselected_domains = request.args.getlist('domains')
    
    return render_template(
        'visualizations/generate.html',
        domains=available_domains,
        recent_visualizations=recent_visualizations,
        preselected_domains=preselected_domains,
        core_available=VISUALIZATION_AVAILABLE
    )

@viz_generate_bp.route('/generate', methods=['POST'])
def generate_visualization():
    """Handle visualization generation form submission."""
    # Check if core functionality is available
    if not VISUALIZATION_AVAILABLE:
        flash("Visualization generation is unavailable: Visualization module could not be imported", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))

    # Get form data
    selected_domains = request.form.getlist('domains')
    viz_type = request.form.get('viz_type')
    output_name = request.form.get('output_name')
    similarity_threshold = float(request.form.get('similarity_threshold', 0.5))
    include_summary = 'include_summary' in request.form
    save_data = 'save_data' in request.form

    if viz_type not in {"matrix", "network", "cube"}:
        flash(f"Unknown visualization type: {viz_type}", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))

    # Validate selected domains
    if len(selected_domains) < 2:
        flash("Please select at least two domains for comparison", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))

    # Load and validate domain data before creating any output directory.
    domain_data = {}
    domains_info = []
    for raw_domain_id in selected_domains:
        domain_id = canonical_domain_id(raw_domain_id)
        safe_domain_id = secure_filename(domain_id)
        if not safe_domain_id or safe_domain_id != domain_id:
            flash(f"Invalid domain id: {raw_domain_id}", "error")
            continue

        domain_file = DOMAINS_ROOT / f"{safe_domain_id}.json"
        if not domain_file.exists():
            flash(f"Domain file not found: {raw_domain_id}", "error")
            continue

        try:
            with open(domain_file, 'r') as f:
                data = json.load(f)
        except json.JSONDecodeError:
            flash(f"Failed to parse domain file: {raw_domain_id}", "error")
            continue

        domain_data[safe_domain_id] = data
        domains_info.append({
            'id': safe_domain_id,
            'name': data.get('domain') or data.get('name') or safe_domain_id,
            'description': data.get('description', '')
        })

    if len(domain_data) < 2:
        flash("Please select at least two valid domains", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))

    # Create output directory name if not provided
    if not output_name:
        timestamp = int(time.time())
        domains_part = "_".join(list(domain_data)[:3])
        if len(domain_data) > 3:
            domains_part += f"_plus{len(domain_data)-3}"
        output_name = f"{domains_part}_{viz_type}_{timestamp}"

    # Reduce the name to a single safe path component: secure_filename keeps
    # ASCII letters, digits, "_", "-" and ".", and drops separators and leading dots.
    output_name = secure_filename(output_name) or f"visualization_{int(time.time())}"

    output_path = OUTPUT_DIR / output_name
    if not OUTPUT_DIR.exists():
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if output_path.exists():
        # Append unique identifier if directory already exists
        output_name = f"{output_name}_{uuid.uuid4().hex[:8]}"
        output_path = OUTPUT_DIR / output_name

    output_path.mkdir(parents=True, exist_ok=True)
    visualizations_dir = output_path / "visualizations"
    visualizations_dir.mkdir(exist_ok=True)

    framework = load_framework(domain_data.keys())

    # Set generation status in session
    session['viz_generation'] = {
        'status': 'processing',
        'output_dir': output_name,
        'start_time': time.time()
    }

    # Create metadata file
    metadata = {
        'title': f"Visualization of {', '.join(d['name'] for d in domains_info)}",
        'description': f"Comparison of patterns across {len(domains_info)} domains",
        'domains': [d['id'] for d in domains_info],
        'domain_names': [d['name'] for d in domains_info],
        'visualization_type': viz_type,
        'created_at': time.time(),
        'similarity_threshold': similarity_threshold,
        'generated_by': 'web_interface'
    }

    with open(output_path / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)

    # Save source data if requested
    if save_data:
        data_dir = output_path / 'data'
        data_dir.mkdir(exist_ok=True)
        for domain_id, data in domain_data.items():
            with open(data_dir / f"{domain_id}.json", 'w') as f:
                json.dump(data, f, indent=2)

    # Begin generation based on visualization type
    try:
        if viz_type == 'matrix':
            matrix_visualizer = MatrixVisualizer(framework)
            output_file = visualizations_dir / "similarity_matrix.png"
            matrix_visualizer.visualize_similarity_matrix(
                file_path=output_file,
                pattern_type="property"
            )
        elif viz_type == 'network':
            network_visualizer = NetworkVisualizer(framework)
            output_file = visualizations_dir / "network_graph.png"
            network_visualizer.visualize_full_network(
                file_path=output_file,
                layout="spring"
            )
        else:
            interactive_visualizer = InteractiveVisualizer(framework)
            output_file = visualizations_dir / "3d-cube.html"
            interactive_visualizer.generate_3d_cube_html(
                output_file=output_file,
                title=f"3D Pattern Cube - {', '.join(domain_data)}"
            )

        if not output_file.exists():
            raise RuntimeError(f"Visualizer did not create {output_file}")

        result = str(output_file)

        # Update metadata with result
        metadata['output_file'] = result

        # Generate analysis summary if requested
        if include_summary:
            # For now, skip summary generation as we don't have the method
            # Just mark it as false in metadata
            metadata['has_summary'] = False

        # Update session status
        session['viz_generation'] = {
            'status': 'complete',
            'output_dir': output_name,
            'end_time': time.time()
        }

        flash("Visualization successfully generated", "success")
        return redirect(url_for('visualizations.show_visualization', output_dir=output_name))

    except Exception:
        # Full details go to the server log only; the session cookie, the
        # error marker (served under /output/) and the flash message are client-visible.
        logging.exception("Visualization generation failed")

        # Update session status
        session['viz_generation'] = {
            'status': 'failed',
            'output_dir': output_name,
            'error': 'Visualization generation failed; see the server log for details.',
            'end_time': time.time()
        }

        # Create error marker for the output directory
        with open(output_path / 'error.txt', 'w') as f:
            f.write("Error generating visualization; see the server log for details.\n")

        flash("Failed to generate visualization. See the server log for details.", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))

@viz_generate_bp.route('/generate/status')
def generation_status():
    """Get the status of the current visualization generation."""
    status_data = session.get('viz_generation', {})
    return jsonify(status_data) 

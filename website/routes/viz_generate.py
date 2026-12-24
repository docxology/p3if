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
    
    # Validate selected domains
    if len(selected_domains) < 2:
        flash("Please select at least two domains for comparison", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))
    
    # Create output directory name if not provided
    if not output_name:
        timestamp = int(time.time())
        domains_part = "_".join(selected_domains[:3])
        if len(selected_domains) > 3:
            domains_part += f"_plus{len(selected_domains)-3}"
        output_name = f"{domains_part}_{viz_type}_{timestamp}"
    
    # Reduce the name to a single safe path component: secure_filename keeps
    # ASCII letters, digits, "_", "-" and ".", and drops separators and leading dots.
    output_name = secure_filename(output_name) or f"visualization_{int(time.time())}"
    
    # Create output directory
    output_path = OUTPUT_DIR / output_name
    if not OUTPUT_DIR.exists():
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    if output_path.exists():
        # Append unique identifier if directory already exists
        output_name = f"{output_name}_{uuid.uuid4().hex[:8]}"
        output_path = OUTPUT_DIR / output_name
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Load domain data
    domain_data = {}
    domains_info = []
    for domain_id in selected_domains:
        # Domain ids are plain file stems; reject anything secure_filename would change.
        safe_domain_id = secure_filename(domain_id)
        if not safe_domain_id or safe_domain_id != domain_id:
            flash(f"Invalid domain id: {domain_id}", "error")
            continue
        domain_id = safe_domain_id
        domain_file = DOMAINS_ROOT / f"{domain_id}.json"
        if not domain_file.exists():
            flash(f"Domain file not found: {domain_id}", "error")
            continue
            
        try:
            with open(domain_file, 'r') as f:
                data = json.load(f)
                domain_data[domain_id] = data
                domains_info.append({
                    'id': domain_id,
                    'name': data.get('name', domain_id),
                    'description': data.get('description', '')
                })
        except json.JSONDecodeError:
            flash(f"Failed to parse domain file: {domain_id}", "error")
            continue
    
    if not domain_data:
        flash("No valid domain data found", "error")
        return redirect(url_for('viz_generate_bp.show_generate_form'))
    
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
            matrix_visualizer = MatrixVisualizer(None)  # We'll just use static methods
            # Create output file path
            output_file = output_path / "similarity_matrix.html"
            matrix_visualizer.visualize_similarity_matrix(
                file_path=output_file,
                pattern_type="property"  # default to properties
            )
            result = str(output_file)
        elif viz_type == 'network':
            network_visualizer = NetworkVisualizer(None)  # We'll just use static methods
            # Create output file path
            output_file = output_path / "network_graph.html"
            network_visualizer.visualize_full_network(
                file_path=output_file,
                layout="spring"
            )
            result = str(output_file)
        elif viz_type == 'cube':
            interactive_visualizer = InteractiveVisualizer(None)  # We'll just use static methods
            # Create output file path
            output_file = output_path / "3d_cube.html"
            interactive_visualizer.generate_3d_cube_html(
                output_file=output_file,
                title=f"3D Pattern Cube - {', '.join(selected_domains)}"
            )
            result = str(output_file)
        else:
            flash(f"Unknown visualization type: {viz_type}", "error")
            return redirect(url_for('viz_generate_bp.show_generate_form'))
        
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

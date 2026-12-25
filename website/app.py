#!/usr/bin/env python3
"""
P3IF Website - Main Application

This is the main entry point for the P3IF website, which provides a web interface
to explore and interact with the P3IF framework, including:

1. Documentation browsing
2. Domain exploration
3. Visualization access
4. Framework demonstration
"""

import os
import sys
import secrets
from urllib.parse import urlparse

import markdown
import logging
from flask import Flask, render_template, request, send_from_directory, abort

# Allow launching the app directly (``python website/app.py`` or from the
# ``website/`` directory) without the repository root being on sys.path.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import route modules
from website.paths import OUTPUT_ROOT  # noqa: E402
from website.routes.docs import docs_bp  # noqa: E402
from website.routes.domains import domains_bp  # noqa: E402
from website.routes.visualizations import viz_bp  # noqa: E402
from website.routes.api import api_bp  # noqa: E402
from website.routes.viz_generate import viz_generate_bp  # noqa: E402

# Ensure directories exist
os.makedirs(os.path.join(os.path.dirname(__file__), 'logs'), exist_ok=True)


def _is_same_origin(source: str, host: str) -> bool:
    """Return whether an Origin/Referer value matches the request host."""
    parsed = urlparse(source)
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == host.lower()


def create_app(testing=False):
    """Create and configure the Flask application."""
    from flask import jsonify

    app = Flask(__name__,
                static_folder="static",
                template_folder="templates")

    # Set a secret key for session management. Outside testing, never fall back
    # to a shared constant: generate an ephemeral per-process key when unset.
    secret_key = os.environ.get('FLASK_SECRET_KEY')
    if not secret_key:
        if testing:
            app.secret_key = 'p3if-testing-key'
        else:
            import warnings
            warnings.warn(
                "FLASK_SECRET_KEY not set — using an ephemeral per-process key. "
                "Set FLASK_SECRET_KEY to keep sessions valid across restarts.",
                stacklevel=2,
            )
            app.secret_key = secrets.token_hex(32)
    else:
        app.secret_key = secret_key

    # Register blueprints
    app.register_blueprint(docs_bp, url_prefix='/docs')
    app.register_blueprint(domains_bp, url_prefix='/domains')
    app.register_blueprint(viz_bp, url_prefix='/visualizations')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(viz_generate_bp, url_prefix='/visualizations')

    @app.before_request
    def require_same_origin_for_html_writes():
        """Reject cross-origin state-changing HTML requests (CSRF guard).

        Browsers always include Origin on cross-origin form POSTs, and CORS does
        not stop a simple form submission. API routes opt out because they are a
        JSON surface with their own CORS policy.
        """
        if request.method in {"GET", "HEAD", "OPTIONS"}:
            return None
        if request.path.startswith("/api/"):
            return None
        source = request.headers.get("Origin") or request.headers.get("Referer")
        if not source or not _is_same_origin(source, request.host):
            abort(403)
        return None

    if testing:
        app.config['TESTING'] = True

    @app.route('/')
    def index():
        """Home page route."""
        return render_template('index.html')

    @app.route('/about')
    def about():
        """About page route."""
        return render_template('about.html')

    app.add_url_rule('/', 'home', index)

    @app.context_processor
    def utility_processor():
        """Make utility functions available to templates."""
        def markdown_to_html(md_content):
            return markdown.markdown(md_content, extensions=['fenced_code', 'tables'])
        return dict(markdown_to_html=markdown_to_html)

    # Direct static file serving for specific directories
    @app.route('/output/<path:path>')
    def serve_output(path):
        """Serve files from the output directory."""
        # send_from_directory joins with werkzeug's safe_join, which rejects
        # absolute paths and anything that would escape OUTPUT_ROOT (404).
        return send_from_directory(OUTPUT_ROOT, path)

    app.add_url_rule('/static-output/<path:filename>', 'static_output', serve_output)

    @app.errorhandler(404)
    def page_not_found(e):
        """Handle 404 errors."""
        if request.path.startswith('/api/'):
            return jsonify({
                "status": "error",
                "error": "Not Found",
                "message": "The requested resource was not found",
                "status_code": 404
            }), 404
        try:
            return render_template('404.html'), 404
        except Exception:
            return jsonify({"status": "error", "message": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        """Handle 405 errors."""
        if request.path.startswith('/api/'):
            return jsonify({
                "status": "error",
                "error": "Method Not Allowed",
                "message": "Method not allowed for this endpoint",
                "status_code": 405
            }), 405
        try:
            return render_template('404.html'), 405
        except Exception:
            return jsonify({"status": "error", "message": "Method not allowed"}), 405

    @app.errorhandler(500)
    def server_error(e):
        """Handle 500 errors."""
        if request.path.startswith('/api/'):
            return jsonify({
                "status": "error",
                "error": "Internal Server Error",
                "message": "An unexpected error occurred",
                "status_code": 500
            }), 500
        try:
            return render_template('500.html'), 500
        except Exception:
            return jsonify({"status": "error", "message": "Server error"}), 500

    return app

# Initialize Flask app for direct usage
app = create_app()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(os.path.dirname(__file__), 'logs', 'website.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1',
           host=os.environ.get('P3IF_HOST', '127.0.0.1'), port=5000,
           extra_files=None,  # Don't watch any extra files
           use_reloader=True,
           reloader_interval=1,
           reloader_type="watchdog",
           exclude_patterns=["**/tests/*"])  # Exclude test files from reloader

"""
Comprehensive report generation in PDF, HTML, and JSON formats.
"""
import os
import json
from datetime import datetime
from typing import Dict, Any
from jinja2 import Template
import logging

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate downloadable experiment reports."""

    def __init__(self):
        self.reports_dir = "reports"
        os.makedirs(self.reports_dir, exist_ok=True)

    def generate(self, experiment, format: str = "pdf") -> str:
        """Generate report and return file path."""

        # Gather all experiment data
        report_data = self._gather_data(experiment)

        if format == "json":
            return self._generate_json(report_data, experiment)
        elif format == "html":
            return self._generate_html(report_data, experiment)
        elif format == "pdf":
            return self._generate_pdf(report_data, experiment)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _gather_data(self, experiment) -> Dict[str, Any]:
        """Collect all experiment data for reporting."""
        from app.db.session import SessionLocal
        db = SessionLocal()

        try:
            models = db.query(Model).filter(Model.experiment_id == experiment.id).all()

            data = {
                "experiment_name": experiment.name,
                "experiment_uuid": experiment.uuid,
                "created_at": experiment.created_at.isoformat(),
                "status": experiment.status.value,
                "problem_type": experiment.problem_type.value if experiment.problem_type else None,
                "target_column": experiment.target_column,
                "dataset": {
                    "name": experiment.dataset.name,
                    "rows": experiment.dataset.rows,
                    "columns": experiment.dataset.columns,
                    "missing_values": experiment.dataset.missing_values
                },
                "preprocessing": experiment.preprocessing_steps or [],
                "feature_engineering": experiment.feature_engineering_steps or [],
                "models": [],
                "leaderboard": experiment.leaderboard or []
            }

            for model in models:
                data["models"].append({
                    "name": model.name,
                    "algorithm": model.algorithm,
                    "metrics": model.metrics,
                    "hyperparameters": model.hyperparameters,
                    "training_time": model.training_time_seconds,
                    "is_best": model.is_best
                })

            return data
        finally:
            db.close()

    def _generate_json(self, data: Dict[str, Any], experiment) -> str:
        """Generate JSON report."""
        filepath = os.path.join(self.reports_dir, f"report_{experiment.uuid}.json")
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)
        return filepath

    def _generate_html(self, data: Dict[str, Any], experiment) -> str:
        """Generate HTML report with styling."""
        html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>AutoML Report - {{ experiment_name }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
        h2 { color: #34495e; margin-top: 30px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #3498db; color: white; }
        tr:hover { background: #f5f5f5; }
        .metric { display: inline-block; background: #ecf0f1; padding: 10px 20px; margin: 5px; border-radius: 4px; }
        .best { background: #2ecc71; color: white; }
        .badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; }
        .badge-success { background: #2ecc71; color: white; }
        .badge-info { background: #3498db; color: white; }
    </style>
</head>
<body>
    <div class="container">
        <h1>AutoML Experiment Report</h1>
        <p><strong>Name:</strong> {{ experiment_name }}</p>
        <p><strong>UUID:</strong> {{ experiment_uuid }}</p>
        <p><strong>Status:</strong> <span class="badge badge-success">{{ status }}</span></p>
        <p><strong>Problem Type:</strong> <span class="badge badge-info">{{ problem_type }}</span></p>
        <p><strong>Target Column:</strong> {{ target_column }}</p>

        <h2>Dataset Summary</h2>
        <p>Rows: {{ dataset.rows }} | Columns: {{ dataset.columns }}</p>

        <h2>Preprocessing Steps</h2>
        <ul>
        {% for step in preprocessing %}
            <li>{{ step }}</li>
        {% endfor %}
        </ul>

        <h2>Feature Engineering</h2>
        <ul>
        {% for step in feature_engineering %}
            <li>{{ step }}</li>
        {% endfor %}
        </ul>

        <h2>Model Leaderboard</h2>
        <table>
            <tr>
                <th>Rank</th>
                <th>Model</th>
                <th>Algorithm</th>
                <th>Training Time (s)</th>
                <th>Primary Score</th>
            </tr>
            {% for entry in leaderboard %}
            <tr {% if entry.rank == 1 %}class="best"{% endif %}>
                <td>{{ entry.rank }}</td>
                <td>{{ entry.name }}</td>
                <td>{{ entry.algorithm }}</td>
                <td>{{ "%.2f"|format(entry.training_time) }}</td>
                <td>{{ "%.4f"|format(entry.primary_score) }}</td>
            </tr>
            {% endfor %}
        </table>

        <h2>Best Model Details</h2>
        {% for model in models %}
            {% if model.is_best %}
            <div class="metric best">Algorithm: {{ model.algorithm }}</div>
            <div class="metric best">Training Time: {{ "%.2f"|format(model.training_time) }}s</div>
            <h3>Metrics</h3>
            {% for metric, value in model.metrics.items() %}
                <div class="metric">{{ metric }}: {{ "%.4f"|format(value) }}</div>
            {% endfor %}
            <h3>Hyperparameters</h3>
            <table>
                <tr><th>Parameter</th><th>Value</th></tr>
                {% for param, value in model.hyperparameters.items() %}
                <tr><td>{{ param }}</td><td>{{ value }}</td></tr>
                {% endfor %}
            </table>
            {% endif %}
        {% endfor %}

        <p style="margin-top: 40px; color: #7f8c8d; text-align: center;">
            Generated by AutoML Platform on {{ generated_at }}
        </p>
    </div>
</body>
</html>
        """

        template = Template(html_template)
        html_content = template.render(**data, generated_at=datetime.now().isoformat())

        filepath = os.path.join(self.reports_dir, f"report_{experiment.uuid}.html")
        with open(filepath, "w") as f:
            f.write(html_content)

        return filepath

    def _generate_pdf(self, data: Dict[str, Any], experiment) -> str:
        """Generate PDF report (uses HTML as intermediate)."""
        # For production, use weasyprint or pdfkit
        # Here we generate HTML and note PDF generation
        html_path = self._generate_html(data, experiment)
        pdf_path = html_path.replace(".html", ".pdf")

        try:
            import weasyprint
            weasyprint.HTML(html_path).write_pdf(pdf_path)
            return pdf_path
        except ImportError:
            logger.warning("weasyprint not installed, returning HTML as fallback")
            # Create a note
            with open(pdf_path + ".txt", "w") as f:
                f.write("PDF generation requires weasyprint. Install with: pip install weasyprint\n")
                f.write(f"HTML report available at: {html_path}")
            return html_path  # Return HTML as fallback

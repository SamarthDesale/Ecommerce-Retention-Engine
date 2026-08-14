import os
import io
import pandas as pd
import requests
import json
import plotly
import plotly.express as px
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, make_response
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

app = Flask(__name__)
app.secret_key = "super_secret_retention_key"

base_dir = os.path.abspath(os.path.dirname(__file__))
DEFAULT_URI = 'sqlite:///' + os.path.join(base_dir, 'app.db')
app.config['SQLALCHEMY_DATABASE_URI'] = DEFAULT_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(50), unique=True, nullable=False)
    tenure = db.Column(db.Float, nullable=False)
    cashback_amount = db.Column(db.Float, nullable=False)
    complain = db.Column(db.Float, nullable=False)
    churn_probability = db.Column(db.Float, nullable=True)
    risk_level = db.Column(db.String(20), nullable=True)
    contacted = db.Column(db.Boolean, default=False)


# Create tables if they don't exist
with app.app_context():
    try:
        db.create_all()
    except Exception as e:
        print(f"Warning: Could not create tables. Error: {e}")

FASTAPI_URL = "http://localhost:8000"


def get_risk_level(prob):
    if prob is None:
        return None
    if prob >= 0.75:
        return "critical"
    elif prob >= 0.5:
        return "high"
    elif prob >= 0.25:
        return "medium"
    else:
        return "low"


@app.route('/')
def dashboard():
    try:
        customers = Customer.query.all()
    except SQLAlchemyError as e:
        flash(f"Database error: {str(e)}", "error")
        customers = []

    if not customers:
        return render_template('dashboard.html',
                               customers=[],
                               scatter_json=None,
                               hist_json=None,
                               pie_json=None,
                               box_json=None,
                               bar_json=None,
                               total_customers=0,
                               high_risk_count=0,
                               avg_churn_rate=0.0,
                               contacted_count=0)

    df = pd.DataFrame([{
        'customer_id': c.customer_id,
        'tenure': c.tenure,
        'cashback_amount': c.cashback_amount,
        'complain': c.complain,
        'churn_probability': c.churn_probability if c.churn_probability is not None else 0.0,
        'risk_level': c.risk_level or 'unscored'
    } for c in customers])

    # KPI Metrics
    scored = [c for c in customers if c.churn_probability is not None]
    high_risk_count = sum(1 for c in scored if c.churn_probability > 0.5)
    avg_churn_rate = round(sum(c.churn_probability for c in scored) / len(scored) * 100, 1) if scored else 0.0
    contacted_count = sum(1 for c in customers if c.contacted)

    _layout = dict(
        template="plotly_dark",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, sans-serif", color="#cbd5e1", size=12),
        margin=dict(l=50, r=30, t=20, b=55),
        hoverlabel=dict(bgcolor="#1e293b", bordercolor="#475569", font_size=12),
    )

    # Plot 1: Scatter — Tenure vs Cashback coloured by Churn Risk
    fig1 = px.scatter(df, x="tenure", y="cashback_amount", color="churn_probability",
                      color_continuous_scale="RdYlGn_r",
                      hover_data=["customer_id", "risk_level"],
                      labels={"tenure": "Tenure (months)", "cashback_amount": "Cashback ($)", "churn_probability": "Risk"})
    fig1.update_traces(marker=dict(size=7, opacity=0.82, line=dict(width=0)))
    fig1.update_layout(**_layout,
        xaxis=dict(title_font_size=12, tickfont_size=11,
                   gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        yaxis=dict(title_font_size=12, tickfont_size=11,
                   gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        coloraxis_colorbar=dict(title="Risk", thickness=12, len=0.7,
                                tickfont_size=10, title_font_size=11),
    )
    scatter_json = json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder)

    # Plot 2: Histogram of Churn Probabilities
    fig2 = px.histogram(df, x="churn_probability", nbins=20,
                        color_discrete_sequence=['#3b82f6'],
                        labels={"churn_probability": "Churn Probability", "count": "Customers"})
    fig2.update_layout(**_layout,
        bargap=0.06,
        xaxis=dict(title_font_size=12, tickfont_size=11, tickformat=".0%",
                   gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        yaxis=dict(title="Customers", title_font_size=12, tickfont_size=11,
                   gridcolor="rgba(255,255,255,0.05)", zeroline=False),
    )
    hist_json = json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder)

    # Plot 3: Pie — Risk Segment breakdown
    segment_counts = df['risk_level'].value_counts().reset_index()
    segment_counts.columns = ['segment', 'count']
    segment_color_map = {
        'critical': '#dc2626',
        'high': '#ea580c',
        'medium': '#d97706',
        'low': '#059669',
        'unscored': '#64748b'
    }
    colors = [segment_color_map.get(s, '#64748b') for s in segment_counts['segment']]
    fig3 = px.pie(segment_counts, values='count', names='segment',
                  color_discrete_sequence=colors,
                  hole=0.38)
    fig3.update_traces(
        textposition='inside',
        textinfo='percent+label',
        textfont_size=12,
        insidetextorientation='horizontal',
        pull=[0.03] * len(segment_counts),
        marker=dict(line=dict(color='#080c18', width=2))
    )
    fig3.update_layout(
        template="plotly_dark",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, sans-serif", color="#cbd5e1", size=12),
        margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(orientation="h", yanchor="top", y=-0.05,
                    xanchor="center", x=0.5, font_size=11),
        hoverlabel=dict(bgcolor="#1e293b", bordercolor="#475569", font_size=12),
    )
    pie_json = json.dumps(fig3, cls=plotly.utils.PlotlyJSONEncoder)

    # Plot 4: Box Plot — Churn Probability by Complaints
    fig4 = px.box(df, x="complain", y="churn_probability",
                  color_discrete_sequence=['#0ea5e9'],
                  labels={"complain": "Number of Complaints", "churn_probability": "Churn Probability"})
    fig4.update_layout(**_layout,
        xaxis=dict(title_font_size=12, tickfont_size=11, gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        yaxis=dict(title_font_size=12, tickfont_size=11, gridcolor="rgba(255,255,255,0.05)", zeroline=False, tickformat=".0%"),
    )
    box_json = json.dumps(fig4, cls=plotly.utils.PlotlyJSONEncoder)

    # Plot 5: Bar Chart — Avg Churn Risk by Tenure Cohort
    df['tenure_cohort'] = pd.cut(df['tenure'], bins=[-1, 12, 24, 36, 48, 60, 1000], labels=['0-12m', '13-24m', '25-36m', '37-48m', '49-60m', '60m+'])
    cohort_df = df.groupby('tenure_cohort', observed=False)['churn_probability'].mean().reset_index()
    fig5 = px.bar(cohort_df, x='tenure_cohort', y='churn_probability', text_auto='.1%',
                  color_discrete_sequence=['#14b8a6'],
                  labels={"tenure_cohort": "Tenure Cohort", "churn_probability": "Avg Churn Risk"})
    fig5.update_layout(**_layout,
        xaxis=dict(title_font_size=12, tickfont_size=11, gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        yaxis=dict(title_font_size=12, tickfont_size=11, gridcolor="rgba(255,255,255,0.05)", zeroline=False, tickformat=".0%"),
    )
    fig5.update_traces(textposition="outside")
    bar_json = json.dumps(fig5, cls=plotly.utils.PlotlyJSONEncoder)

    # High-risk customers for table, sorted by risk desc
    high_risk_customers = [c for c in customers if c.churn_probability is not None and c.churn_probability > 0.5]
    high_risk_customers.sort(key=lambda x: x.churn_probability, reverse=True)

    return render_template('dashboard.html',
                           customers=high_risk_customers,
                           scatter_json=scatter_json,
                           hist_json=hist_json,
                           pie_json=pie_json,
                           box_json=box_json,
                           bar_json=bar_json,
                           total_customers=len(customers),
                           high_risk_count=high_risk_count,
                           avg_churn_rate=avg_churn_rate,
                           contacted_count=contacted_count)


@app.route('/api/engine-status')
def engine_status():
    """Proxy FastAPI health check — called from the browser for the status pill."""
    try:
        response = requests.get(f"{FASTAPI_URL}/health", timeout=3)
        data = response.json()
        return jsonify({"online": data.get("model_loaded", False), "detail": data})
    except Exception as e:
        return jsonify({"online": False, "detail": str(e)}), 200


@app.route('/api/stats')
def api_stats():
    """Return JSON summary stats for the dashboard KPI cards."""
    try:
        customers = Customer.query.all()
        scored = [c for c in customers if c.churn_probability is not None]
        high_risk = [c for c in scored if c.churn_probability > 0.5]
        avg = round(sum(c.churn_probability for c in scored) / len(scored) * 100, 1) if scored else 0.0
        contacted = sum(1 for c in customers if c.contacted)
        return jsonify({
            "total": len(customers),
            "high_risk": len(high_risk),
            "avg_churn_rate": avg,
            "contacted": contacted
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/charts')
def api_charts():
    """Return Plotly chart JSON for live dashboard updates (plain arrays, no binary encoding)."""
    try:
        customers = Customer.query.all()
        if not customers:
            return jsonify({"scatter": None, "hist": None, "pie": None, "box": None, "bar": None})

        # Build plain Python lists — avoids Plotly's bdata binary encoding
        tenure_vals      = [c.tenure for c in customers]
        cashback_vals    = [c.cashback_amount for c in customers]
        churn_vals       = [c.churn_probability if c.churn_probability is not None else 0.0 for c in customers]
        cust_ids         = [c.customer_id for c in customers]
        risk_levels      = [c.risk_level or 'unscored' for c in customers]
        complain_vals    = [c.complain for c in customers]


        _base = {
            "template": "plotly_dark",
            "plot_bgcolor": "rgba(0,0,0,0)",
            "paper_bgcolor": "rgba(0,0,0,0)",
            "font": {"family": "Outfit, sans-serif", "color": "#cbd5e1", "size": 12},
            "margin": {"l": 50, "r": 30, "t": 20, "b": 55},
            "hoverlabel": {"bgcolor": "#1e293b", "bordercolor": "#475569", "font": {"size": 12}}
        }

        # ── Scatter ──────────────────────────────────────────────────────────
        scatter = {
            "data": [{
                "type": "scatter",
                "mode": "markers",
                "x": tenure_vals,
                "y": cashback_vals,
                "text": [f"ID: {i}<br>Risk: {r}<br>Prob: {p:.0%}"
                         for i, r, p in zip(cust_ids, risk_levels, churn_vals)],
                "hoverinfo": "text",
                "marker": {
                    "color": churn_vals,
                    "colorscale": "RdYlGn_r",
                    "showscale": True,
                    "colorbar": {"title": "Risk", "thickness": 12, "len": 0.7,
                                 "tickfont": {"size": 10}},
                    "size": 7,
                    "opacity": 0.82,
                    "line": {"width": 0}
                }
            }],
            "layout": {**_base,
                "xaxis": {"title": "Tenure (months)", "title_font": {"size": 12},
                          "tickfont": {"size": 11},
                          "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False},
                "yaxis": {"title": "Cashback ($)", "title_font": {"size": 12},
                          "tickfont": {"size": 11},
                          "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False}
            }
        }

        # ── Histogram ────────────────────────────────────────────────────────
        hist = {
            "data": [{
                "type": "histogram",
                "x": churn_vals,
                "nbinsx": 20,
                "marker": {"color": "#3b82f6"},
                "opacity": 0.85
            }],
            "layout": {**_base,
                "bargap": 0.06,
                "xaxis": {"title": "Churn Probability", "title_font": {"size": 12},
                          "tickfont": {"size": 11}, "tickformat": ".0%",
                          "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False},
                "yaxis": {"title": "Customers", "title_font": {"size": 12},
                          "tickfont": {"size": 11},
                          "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False}
            }
        }

        # ── Pie ───────────────────────────────────────────────────────────────
        from collections import Counter
        seg_counts = Counter(risk_levels)
        color_map = {'critical': '#dc2626', 'high': '#ea580c', 'medium': '#d97706',
                     'low': '#059669', 'unscored': '#64748b'}
        seg_labels = list(seg_counts.keys())
        seg_values = list(seg_counts.values())
        seg_colors = [color_map.get(s, '#64748b') for s in seg_labels]
        pie = {
            "data": [{
                "type": "pie",
                "labels": seg_labels,
                "values": seg_values,
                "hole": 0.38,
                "pull": [0.03] * len(seg_labels),
                "marker": {"colors": seg_colors,
                           "line": {"color": "#080c18", "width": 2}},
                "textinfo": "percent+label",
                "textposition": "inside",
                "textfont": {"size": 12},
                "insidetextorientation": "horizontal",
                "hoverinfo": "label+value+percent"
            }],
            "layout": {
                "template": "plotly_dark",
                "plot_bgcolor": "rgba(0,0,0,0)",
                "paper_bgcolor": "rgba(0,0,0,0)",
                "font": {"family": "Outfit, sans-serif", "color": "#cbd5e1", "size": 12},
                "margin": {"l": 20, "r": 20, "t": 20, "b": 20},
                "legend": {"orientation": "h", "yanchor": "top", "y": -0.05,
                           "xanchor": "center", "x": 0.5, "font": {"size": 11}},
                "hoverlabel": {"bgcolor": "#1e293b", "bordercolor": "#475569",
                               "font": {"size": 12}}
            }
        }

        # ── Box ───────────────────────────────────────────────────────────────
        box = {
            "data": [{
                "type": "box",
                "x": complain_vals,
                "y": churn_vals,
                "marker": {"color": "#0ea5e9"}
            }],
            "layout": {**_base,
                "xaxis": {"title": "Number of Complaints", "title_font": {"size": 12},
                          "tickfont": {"size": 11}, "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False},
                "yaxis": {"title": "Churn Probability", "title_font": {"size": 12},
                          "tickfont": {"size": 11}, "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False, "tickformat": ".0%"}
            }
        }

        # ── Bar ───────────────────────────────────────────────────────────────
        df = pd.DataFrame({'tenure': tenure_vals, 'churn_probability': churn_vals})
        df['tenure_cohort'] = pd.cut(df['tenure'], bins=[-1, 12, 24, 36, 48, 60, 1000], labels=['0-12m', '13-24m', '25-36m', '37-48m', '49-60m', '60m+'])
        cohort_df = df.groupby('tenure_cohort', observed=False)['churn_probability'].mean().reset_index()
        bar = {
            "data": [{
                "type": "bar",
                "x": cohort_df['tenure_cohort'].tolist(),
                "y": cohort_df['churn_probability'].tolist(),
                "text": [f"{v:.1%}" for v in cohort_df['churn_probability']],
                "textposition": "outside",
                "marker": {"color": "#14b8a6"}
            }],
            "layout": {**_base,
                "xaxis": {"title": "Tenure Cohort", "title_font": {"size": 12},
                          "tickfont": {"size": 11}, "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False},
                "yaxis": {"title": "Avg Churn Risk", "title_font": {"size": 12},
                          "tickfont": {"size": 11}, "gridcolor": "rgba(255,255,255,0.05)", "zeroline": False, "tickformat": ".0%"}
            }
        }

        return jsonify({"scatter": scatter, "hist": hist, "pie": pie, "box": box, "bar": bar})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/offer', methods=['POST'])
def offer_promo():
    """Mark a customer as contacted (Offer Promo)."""
    data = request.get_json()
    customer_id = data.get("customer_id") if data else None
    if not customer_id:
        return jsonify({"success": False, "message": "No customer_id provided"}), 400
    try:
        cust = Customer.query.filter_by(customer_id=str(customer_id)).first()
        if not cust:
            return jsonify({"success": False, "message": "Customer not found"}), 404
        cust.contacted = True
        db.session.commit()
        return jsonify({"success": True, "message": f"Promo offer sent to customer {customer_id}!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/export')
def export_csv():
    """Export high-risk customers as a downloadable CSV."""
    try:
        customers = Customer.query.filter(
            Customer.churn_probability.isnot(None),
            Customer.churn_probability > 0.5
        ).order_by(Customer.churn_probability.desc()).all()

        rows = [{
            "customer_id": c.customer_id,
            "tenure": c.tenure,
            "cashback_amount": c.cashback_amount,
            "complain": c.complain,
            "churn_probability": round(c.churn_probability * 100, 1),
            "risk_level": c.risk_level or "unscored",
            "contacted": c.contacted
        } for c in customers]

        df = pd.DataFrame(rows)
        output = io.StringIO()
        df.to_csv(output, index=False)
        output.seek(0)

        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = "attachment; filename=high_risk_customers.csv"
        response.headers["Content-type"] = "text/csv"
        return response
    except Exception as e:
        flash(f"Export failed: {str(e)}", "error")
        return redirect(url_for('dashboard'))


@app.route('/setup_db', methods=['POST'])
def setup_db():
    user = request.form.get('db_user')
    password = request.form.get('db_pass')
    host = request.form.get('db_host')
    name = request.form.get('db_name')

    uri = f"mysql+pymysql://{user}:{password}@{host}/{name}"
    app.config['SQLALCHEMY_DATABASE_URI'] = uri

    if 'sqlalchemy' in app.extensions:
        try:
            app.extensions['sqlalchemy']._engines.clear()
        except AttributeError:
            pass

    try:
        db.create_all()
        flash("Successfully connected to MySQL database!", "success")
    except Exception as e:
        app.config['SQLALCHEMY_DATABASE_URI'] = DEFAULT_URI
        if 'sqlalchemy' in app.extensions:
            try:
                app.extensions['sqlalchemy']._engines.clear()
            except AttributeError:
                pass
        flash(f"Failed to connect to MySQL database. Reverted to local DB. Error: {e}", "error")

    return redirect(url_for('dashboard'))


@app.route('/upload', methods=['POST'])
def upload_csv():
    if 'file' not in request.files:
        flash("No file part", "error")
        return redirect(url_for('dashboard'))

    file = request.files['file']
    if file.filename == '':
        flash("No selected file", "error")
        return redirect(url_for('dashboard'))

    if file and file.filename.endswith('.csv'):
        try:
            df = pd.read_csv(file)

            col_map = {
                'customerid': 'customer_id',
                'tenure': 'tenure',
                'cashbackamount': 'cashback_amount',
                'complain': 'complain'
            }
            df.columns = [str(c).lower().strip() for c in df.columns]
            df.rename(columns=col_map, inplace=True)

            req_cols = ['customer_id', 'tenure', 'cashback_amount', 'complain']
            if not all(col in df.columns for col in req_cols):
                flash(f"CSV must contain columns: {', '.join(req_cols)}", "error")
                return redirect(url_for('dashboard'))

            df.fillna(0, inplace=True)

            added_count = 0
            for _, row in df.iterrows():
                existing = Customer.query.filter_by(customer_id=str(row['customer_id'])).first()
                if not existing:
                    new_cust = Customer(
                        customer_id=str(row['customer_id']),
                        tenure=float(row['tenure']),
                        cashback_amount=float(row['cashback_amount']),
                        complain=float(row['complain'])
                    )
                    db.session.add(new_cust)
                    added_count += 1

            db.session.commit()
            flash(f"Successfully uploaded {added_count} new customers. Now click 'Sync Model' to score them.", "success")
        except Exception as e:
            flash(f"Error processing CSV: {str(e)}", "error")
    else:
        flash("Please upload a valid .csv file.", "error")

    return redirect(url_for('dashboard'))


@app.route('/sync', methods=['POST'])
def sync_model():
    unscored = Customer.query.filter_by(churn_probability=None).all()

    if not unscored:
        flash("All customers are already scored.", "info")
        return redirect(url_for('dashboard'))

    payload = []
    for c in unscored:
        payload.append({
            "customer_id": c.customer_id,
            "Tenure": c.tenure,
            "CashbackAmount": c.cashback_amount,
            "Complain": c.complain
        })

    try:
        response = requests.post(f"{FASTAPI_URL}/predict", json=payload, timeout=30)
        response.raise_for_status()
        predictions = response.json()

        for pred in predictions:
            cust = Customer.query.filter_by(customer_id=pred['customer_id']).first()
            if cust:
                cust.churn_probability = pred['churn_probability']
                cust.risk_level = pred.get('risk_level') or get_risk_level(pred['churn_probability'])

        db.session.commit()
        flash(f"Successfully scored {len(predictions)} customers!", "success")
    except requests.exceptions.ConnectionError:
        flash("Cannot connect to the FastAPI engine. Please start it first: uvicorn main:app --reload --port 8000", "error")
    except requests.exceptions.RequestException as e:
        flash(f"Failed to connect to FastAPI microservice. Error: {e}", "error")
    except Exception as e:
        flash(f"Error during sync: {e}", "error")

    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)

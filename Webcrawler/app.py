from flask import Flask, request, render_template_string, redirect, url_for, flash
from crawler import Crawler
from indexer import SearchEngine
import sys
import os

app = Flask(__name__)
app.secret_key = "super_secret_key"  # Required for flashing messages
engine = SearchEngine()

# CSS Styling
STYLES = """
<style>
    body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; line-height: 1.6; }
    nav { margin-bottom: 30px; padding-bottom: 20px; border-bottom: 1px solid #eee; }
    nav a { margin-right: 15px; text-decoration: none; color: #007bff; font-weight: bold; }
    nav a:hover { text-decoration: underline; }

    input[type="text"] { width: 70%; padding: 10px; font-size: 16px; border: 1px solid #ddd; border-radius: 4px; }
    button { padding: 10px 20px; font-size: 16px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
    button:hover { background: #0056b3; }

    .result { margin-bottom: 20px; padding: 10px; background: #f9f9f9; border-radius: 4px; }
    .result a { font-size: 18px; color: #1a0dab; text-decoration: none; }
    .url { color: #006621; font-size: 13px; }
    .stats { color: #666; font-size: 14px; margin-top: 5px; }

    .flash { padding: 15px; background: #d4edda; color: #155724; border: 1px solid #c3e6cb; border-radius: 4px; margin-bottom: 20px; }
    .error { background: #f8d7da; color: #721c24; border-color: #f5c6cb; }
    .card { border: 1px solid #ddd; padding: 20px; border-radius: 8px; margin-top: 20px; background: #fff; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
</style>
"""

# HTML Templates
NAVBAR = """
<nav>
    <a href="/">🔍 Search</a>
    <a href="/dashboard">⚙️ Add Websites</a>
    <a href="/reset" onclick="return confirm('Are you sure you want to wipe the database?');" style="color: red;">❌ Reset Database</a>
</nav>
"""

HOME_HTML = STYLES + NAVBAR + """
<h1>🔍 Custom Search Engine</h1>
<form action="/" method="GET">
    <input type="text" name="q" placeholder="Search your indexed sites..." value="{{ query }}">
    <button type="submit">Search</button>
</form>

{% if query %}
    <h3>Results for "{{ query }}"</h3>
    <hr>
    {% if results %}
        {% for url, score in results %}
            <div class="result">
                <div class="url">{{ url }}</div>
                <a href="{{ url }}">{{ url }}</a>
                <div class="stats">Relevance Score: {{ "%.4f"|format(score) }}</div>
            </div>
        {% endfor %}
    {% else %}
        <p>No results found.</p>
    {% endif %}
{% else %}
    <div style="margin-top: 50px; text-align: center; color: #777;">
        <p>Enter a query above to search.</p>
        <p>Go to <b>Add Websites</b> to populate the engine.</p>
    </div>
{% endif %}
"""

DASHBOARD_HTML = STYLES + NAVBAR + """
<h1>⚙️ Engine Dashboard</h1>

{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    {% for category, message in messages %}
      <div class="flash {{ category }}">{{ message }}</div>
    {% endfor %}
  {% endif %}
{% endwith %}

<div class="card">
    <h2>🕷️ Crawl a New Website</h2>
    <p>Enter a starting URL (Seed). The engine will crawl up to 20 pages on that domain.</p>
    <form action="/crawl" method="POST">
        <input type="text" name="seed_url" placeholder="https://example.com" required>
        <button type="submit">Start Crawling</button>
    </form>
    <p><i>Note: This may take 10-20 seconds. Please wait.</i></p>
</div>

<div class="card">
    <h2>📊 Database Stats</h2>
    <p><strong>Indexed Documents:</strong> {{ doc_count }}</p>
    <p><strong>Known Words:</strong> {{ word_count }}</p>
</div>
"""


@app.route("/")
def home():
    query = request.args.get('q', '')
    results = []
    if query:
        if not engine.inverted_index:
            engine.load_data()
        results = engine.search(query)
    return render_template_string(HOME_HTML, query=query, results=results)


@app.route("/dashboard")
def dashboard():
    engine.load_data()
    doc_count = len(engine.documents)
    word_count = len(engine.inverted_index)
    return render_template_string(DASHBOARD_HTML, doc_count=doc_count, word_count=word_count)


@app.route("/crawl", methods=['POST'])
def crawl_endpoint():
    seed_url = request.form.get('seed_url')

    if not seed_url.startswith("http"):
        flash("Error: URL must start with http:// or https://", "error")
        return redirect(url_for('dashboard'))

    try:
        # Run the crawler logic
        spider = Crawler(seed_url, max_pages=20)
        new_data = spider.crawl()

        if new_data:
            engine.load_data()  # Ensure we have latest data before merging
            engine.update_index(new_data)
            flash(f"Success! Indexed {len(new_data)} new pages from {seed_url}.", "success")
        else:
            flash("Failed to index. The site might be blocking bots or empty.", "error")

    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")

    return redirect(url_for('dashboard'))


@app.route("/reset")
def reset_db():
    if os.path.exists("search_data.json"):
        os.remove("search_data.json")
        engine.documents = {}
        engine.inverted_index = {}
        flash("Database wiped clean.", "success")
    return redirect(url_for('dashboard'))


if __name__ == "__main__":
    # Load data on start
    engine.load_data()
    app.run(debug=True)
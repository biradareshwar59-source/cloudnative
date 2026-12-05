from datetime import datetime, timedelta, timezone
import uuid
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

GRANTS = []

HTML_PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Just-in-Time Access Simulator</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 780px; margin: 40px auto; padding: 0 16px; background: #f6f8fa; color: #1f2328; }
    .card { background: #fff; border: 1px solid #d0d7de; border-radius: 8px; padding: 20px; margin-bottom: 20px; }
    input, select, button { padding: 8px 12px; margin: 6px 4px 6px 0; border-radius: 6px; border: 1px solid #d0d7de; }
    button { background: #1f883d; color: #fff; border: none; cursor: pointer; font-weight: 600; }
    button.revoke { background: #cf222e; padding: 5px 10px; font-size: 12px; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e5e7eb; font-size: 14px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Just-in-Time Access Simulator</h2>
    <p>Request temporary elevated access with automatic expiration.</p>
    <form method="post" action="/grant">
      <input type="text" name="user" placeholder="User (e.g. shiva)" required>
      <select name="role">
        <option value="CloudAdmin">CloudAdmin</option>
        <option value="DBReader">DBReader</option>
        <option value="DeployOperator">DeployOperator</option>
      </select>
      <input type="number" name="minutes" value="15" min="1" max="1440" style="width: 90px;" required>
      <span>minutes</span>
      <button type="submit">Grant Access</button>
    </form>
  </div>

  <div class="card">
    <h3>Active & Recent Grants</h3>
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>User</th>
          <th>Role</th>
          <th>Status</th>
          <th>Expires (UTC)</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        {% for g in grants %}
        <tr>
          <td>{{ g.id }}</td>
          <td>{{ g.user }}</td>
          <td>{{ g.role }}</td>
          <td>{{ g.status }}</td>
          <td>{{ g.expires_at }}</td>
          <td>
            {% if g.status == "ACTIVE" %}
            <form method="post" action="/revoke/{{ g.id }}" style="display:inline;">
              <button class="revoke" type="submit">Revoke</button>
            </form>
            {% else %}
            -
            {% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</body>
</html>
"""

def refresh_grants():
    now = datetime.now(timezone.utc)
    for g in GRANTS:
        if g["status"] == "ACTIVE" and now >= g["_expires_dt"]:
            g["status"] = "EXPIRED"

@app.route("/")
def index():
    refresh_grants()
    return render_template_string(HTML_PAGE, grants=GRANTS)

@app.route("/grant", methods=["POST"])
def grant_access():
    refresh_grants()
    user = request.form.get("user", "").strip()
    role = request.form.get("role", "DBReader").strip()
    minutes = int(request.form.get("minutes", 15))
    now = datetime.now(timezone.utc)
    expires_dt = now + timedelta(minutes=minutes)
    GRANTS.insert(0, {
        "id": str(uuid.uuid4())[:8],
        "user": user or "unknown",
        "role": role,
        "status": "ACTIVE",
        "_expires_dt": expires_dt,
        "expires_at": expires_dt.strftime("%Y-%m-%d %H:%M:%S")
    })
    return index()

@app.route("/revoke/<grant_id>", methods=["POST"])
def revoke_access(grant_id):
    for g in GRANTS:
        if g["id"] == grant_id and g["status"] == "ACTIVE":
            g["status"] = "REVOKED"
    refresh_grants()
    return index()

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)

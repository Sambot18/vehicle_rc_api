from flask import Flask, jsonify, request, abort
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
from collections import OrderedDict

app = Flask(__name__)
CORS(app)

DESIRED_ORDER = [
    "Owner Name", "Father's Name", "Owner Serial No", "Model Name", "Maker Model",
    "Vehicle Class", "Fuel Type", "Fuel Norms", "Registration Date", "Insurance Company",
    "Insurance No", "Insurance Expiry", "Insurance Upto", "Fitness Upto", "Tax Upto",
    "PUC No", "PUC Upto", "Financier Name", "Registered RTO", "Address", "City Name", "Phone"
]

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.159 Safari/537.36"
)

def fetch_rc_page(rc_number: str, timeout: int = 10) -> str:
    url = f"https://vahanx.in/rc-search/{rc_number}"
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text

def parse_vehicle_data(html: str) -> OrderedDict:
    soup = BeautifulSoup(html, "html.parser")
    data = {}
    for key in DESIRED_ORDER:
        span = soup.find("span", string=lambda s: s and s.strip() == key)
        if not span:
            data[key] = None
            continue
        div = span.find_parent("div")
        p = div.find("p") if div else None
        data[key] = p.get_text(strip=True) if p else None
    return OrderedDict((k, data[k]) for k in DESIRED_ORDER)

@app.route("/rc/<rc_number>", methods=["GET"])
def rc_lookup(rc_number: str):
    rc_number = rc_number.strip().upper()
    if not rc_number:
        abort(400, "RC number required")
    try:
        html = fetch_rc_page(rc_number)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": "Failed fetching source", "detail": str(e)}), 502
    details = parse_vehicle_data(html)
    if all(v is None or v == "" for v in details.values()):
        return jsonify({"rc_number": rc_number, "found": False, "details": {}, "message": "No details found"}), 404
    return jsonify({"rc_number": rc_number, "found": True, "details": details}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(__import__("os").environ.get("PORT", 5000)))
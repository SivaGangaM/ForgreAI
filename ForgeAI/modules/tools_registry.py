import ast, operator, datetime, requests, re

REGISTRY = {
    "csv_lookup": {"description": "Search tabular catalogue or inventory rows from uploaded CSV documents."},
    "calculator": {"description": "Perform arithmetic calculations."},
    "weather": {"description": "Get current weather from the public Open-Meteo API; requires a location."},
    "current_date": {"description": "Return today's date."},
}

_ALLOWED = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
    ast.UAdd: operator.pos, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
}
def safe_calculate(expression):
    tree = ast.parse(expression, mode="eval")
    def walk(n):
        if isinstance(n, ast.Expression): return walk(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _ALLOWED: return _ALLOWED[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _ALLOWED: return _ALLOWED[type(n.op)](walk(n.operand))
        raise ValueError("Only numeric arithmetic is allowed.")
    return walk(tree)

def run_tool(name, query, docs):
    if name == "current_date":
        return datetime.date.today().isoformat()
    if name == "calculator":
        expr = query.strip().replace("calculate", "").strip()
        try: return str(safe_calculate(expr))
        except Exception as e: return f"Calculator could not evaluate expression: {e}"
    if name == "csv_lookup":
        matches = []
        terms = set(re.findall(r"[a-z0-9]+", query.lower()))
        for d in docs:
            if d["source"].lower().endswith(".csv"):
                for line in d["text"].splitlines():
                    if terms & set(re.findall(r"[a-z0-9]+", line.lower())):
                        matches.append(f"{d['source']}: {line}")
        return "\n".join(matches[:10]) if matches else "No matching CSV rows found."
    if name == "weather":
        # Geocoding and forecast are public, keyless Open-Meteo endpoints.
        location = query.strip()
        try:
            geo = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                params={"name": location, "count": 1, "language": "en", "format": "json"}, timeout=10).json()
            results = geo.get("results", [])
            if not results: return f"Could not find location: {location}"
            place = results[0]
            data = requests.get("https://api.open-meteo.com/v1/forecast",
                params={"latitude": place["latitude"], "longitude": place["longitude"], "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"}, timeout=10).json()
            return f"{place['name']}: {data.get('current', {})}"
        except Exception as e:
            return f"Weather API unavailable: {e}"
    return "Tool not found."

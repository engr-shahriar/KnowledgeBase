"""Module 05: দুটি tool-এর MCP server: get_weather (পড়া) ও create_task (লেখা, idempotent)।

চালানো:  pip install "mcp>=2,<3" ;  MCP_TOKEN=... python3 m05_mcp_server.py
ঠিকানা:  http://localhost:8901/mcp
"""
import hashlib, json, os, sqlite3, urllib.parse, urllib.request

DB = os.getenv("TASK_DB", "tasks.db")
PRACTICE = os.getenv("OPENAI_API_KEY") == "practice"
CITIES = {"dhaka": (23.81, 90.41), "chattogram": (22.36, 91.78), "sylhet": (24.90, 91.87)}


def get_weather(city: str) -> dict:
    """একটি শহরের আজকের আবহাওয়া দেয়। city ইংরেজিতে: Dhaka, Chattogram বা Sylhet।"""
    spot = CITIES.get(city.strip().lower())
    if not spot:
        return {"error": f"অচেনা শহর '{city}'। এর একটি দাও: {', '.join(CITIES)}"}
    if PRACTICE:
        return {"city": city, "temp_max_c": 27.5, "rain_mm": 12.0, "note": "practice data"}
    query = urllib.parse.urlencode({
        "latitude": spot[0], "longitude": spot[1], "timezone": "Asia/Dhaka",
        "daily": "temperature_2m_max,precipitation_sum", "forecast_days": 1})
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=10) as r:
        day = json.load(r)["daily"]
    return {"city": city, "temp_max_c": day["temperature_2m_max"][0], "rain_mm": day["precipitation_sum"][0]}


def create_task(title: str, due: str) -> dict:
    """একটি কাজ (task) তৈরি করে। একই title ও due দিলে নতুন তৈরি না করে আগেরটাই ফেরত দেয়।
    due অবশ্যই YYYY-MM-DD।"""
    normal = " ".join(title.lower().split())
    key = hashlib.sha256(f"{normal}|{due}".encode()).hexdigest()[:16]
    with sqlite3.connect(DB, timeout=10) as db:
        db.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, key TEXT UNIQUE, title TEXT, due TEXT)")
        created = db.execute("INSERT INTO tasks (key, title, due) VALUES (?,?,?) ON CONFLICT(key) DO NOTHING",
                             (key, title, due)).rowcount == 1
        task_id = db.execute("SELECT id FROM tasks WHERE key = ?", (key,)).fetchone()[0]
    return {"task_id": task_id, "created": created, "idempotency_key": key}


def main():
    import hmac
    import uvicorn
    from mcp.server.mcpserver import MCPServer
    from mcp.server.transport_security import TransportSecuritySettings
    from mcp.types import ToolAnnotations

    token = os.environ["MCP_TOKEN"]              # token ছাড়া server চালুই হবে না
    server = MCPServer("task-tools")
    server.tool(annotations=ToolAnnotations(read_only_hint=True))(get_weather)
    server.tool(annotations=ToolAnnotations(destructive_hint=False, idempotent_hint=True))(create_task)
    hosts = os.getenv("MCP_ALLOWED_HOSTS", "localhost:8901,127.0.0.1:8901,host.docker.internal:8901")
    app = server.streamable_http_app(
        stateless_http=True, json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=hosts.split(",")))

    async def guarded(scope, receive, send):     # প্রতিটি request-এ Bearer token পরীক্ষা
        if scope["type"] == "http":
            given = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(given, f"Bearer {token}".encode()):
                await send({"type": "http.response.start", "status": 401, "headers": []})
                return await send({"type": "http.response.body", "body": b"unauthorized"})
        await app(scope, receive, send)

    uvicorn.run(guarded, host=os.getenv("MCP_HOST", "127.0.0.1"), port=8901)


if __name__ == "__main__":
    main()

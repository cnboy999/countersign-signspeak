"""CounterSign demo server (stdlib only).

Run:  python3 app.py            # mock translator, offline
      SIGN_SPEAK_API_KEY=... python3 app.py   # real IRIS 5

Customer screen at /  (large text, high contrast, visual ready-alert).
API: POST /api/clip (raw clip bytes -> order card)
     POST /api/order/<n>/confirm|correct|ready|done   {"text": ...} for correct
     POST /api/staff/<reply_id>
     GET  /api/board
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from countersign import Counter

counter = Counter()

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CounterSign</title><style>
body{font-family:sans-serif;background:#0d1117;color:#e6edf3;margin:2rem}
.card{border:3px solid #58a6ff;border-radius:16px;padding:1.5rem;margin:1rem 0}
.big{font-size:3rem;font-weight:700}.num{font-size:1.5rem;color:#8b949e}
.ready{border-color:#3fb950;animation:pulse 1s infinite alternate}
@keyframes pulse{from{background:#0d1117}to{background:#12351c}}
button{font-size:1.4rem;padding:.8rem 1.4rem;margin:.3rem;border-radius:10px}
</style></head><body>
<h1>CounterSign — service counter bridge</h1>
<div id="board"></div>
<button onclick="clip()">🎥 Customer signs (demo clip)</button>
<div id="staff"></div>
<script>
async function refresh(){const b=await (await fetch('/api/board')).json();
 document.getElementById('board').innerHTML=b.orders.map(o=>
  `<div class="card ${o.alert?'ready':''}"><div class="num">Order #${o.number} · ${o.state}</div>
   <div class="big">${o.text}</div>
   ${o.state=='draft'?`<button onclick="act(${o.number},'confirm')">✓ Confirm</button>
   <button onclick="correct(${o.number})">✎ Correct</button>`:''}
   ${o.state=='confirmed'?`<button onclick="act(${o.number},'ready')">Staff: ready</button>`:''}
   ${o.state=='ready'?`<div class="big">✅ Ready — please come to the counter</div>
   <button onclick="act(${o.number},'done')">Picked up</button>`:''}</div>`).join('')
  +(b.last_staff_message?`<div class="card"><div class="big">${b.last_staff_message.pictogram} ${b.last_staff_message.text}</div></div>`:'');
 document.getElementById('staff').innerHTML='<h2>Staff one-tap replies</h2>'+b.staff_replies.map(r=>
  `<button onclick="staff('${r.id}')">${r.pictogram} ${r.id}</button>`).join('');}
async function clip(){await fetch('/api/clip',{method:'POST',body:'demo'});refresh();}
async function act(n,a){await fetch(`/api/order/${n}/${a}`,{method:'POST'});refresh();}
async function correct(n){const t=prompt('Corrected order text:');if(t)
 await fetch(`/api/order/${n}/correct`,{method:'POST',body:JSON.stringify({text:t})});refresh();}
async function staff(id){await fetch(`/api/staff/${id}`,{method:'POST'});refresh();}
refresh();setInterval(refresh,3000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/board":
            self._json(counter.board())
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            if self.path == "/api/clip":
                self._json(counter.new_order_from_clip(raw).to_dict())
            elif self.path.startswith("/api/staff/"):
                self._json(counter.staff_reply(self.path.rsplit("/", 1)[1]))
            elif self.path.startswith("/api/order/"):
                _, _, _, num, action = self.path.split("/")
                card = counter.orders[int(num)]
                if action == "confirm":
                    card.confirm()
                elif action == "correct":
                    card.correct(json.loads(raw or b"{}")["text"])
                elif action == "ready":
                    card.mark_ready()
                elif action == "done":
                    card.complete()
                else:
                    raise ValueError(f"unknown action {action}")
                self._json(card.to_dict())
            else:
                self._json({"error": "not found"}, 404)
        except (ValueError, KeyError) as exc:
            self._json({"error": str(exc)}, 400)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("CounterSign on http://127.0.0.1:8765 (mock translator unless SIGN_SPEAK_API_KEY set)")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

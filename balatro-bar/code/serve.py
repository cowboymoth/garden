"""Fake clock + preview page. Understands the same messages as the real TC002:
   POST /api/custom?name=...  a screenful of pixels
   POST /api/switchDiyApp     "show that app now"
The page listens on /live and draws whatever arrives."""
import http.server, json, os, sys, threading, time
# Options: --lan lets another computer on your Wi-Fi send to this fake clock; a number picks the port;
# --auto-quit stops the server once no preview page has been open for 5 minutes.
HOST = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
PORT = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8652)
os.chdir(os.path.dirname(os.path.abspath(__file__)))
new, latest, count = threading.Condition(), None, 0
viewers, last_seen, IDLE = 0, time.time(), float(os.environ.get("BAR_IDLE", 300))

class Clock(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
    def do_POST(self):
        global latest, count
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            for d in json.loads(body or b"{}").get("draw", []):
                if "db" in d and d["db"][:4] == [0, 0, 52, 16]:
                    with new: latest = json.dumps(d["db"][4]); count += 1; new.notify_all()
            code = 200
        except Exception as e: print("bad message:", e, flush=True); code = 400
        self.send_response(code); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"{}")
    def do_GET(self):
        if self.path != "/live": return super().do_GET()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        global viewers, last_seen
        with new: viewers += 1
        seen = count
        try:
            while True:
                with new:
                    new.wait_for(lambda: count != seen, 10); fresh, seen, frame = count != seen, count, latest
                self.wfile.write(f"data: {frame}\n\n".encode() if fresh else b": still here\n\n"); self.wfile.flush()
        except OSError: pass
        finally:
            with new: viewers -= 1; last_seen = time.time()

def auto_quit():
    while viewers or time.time() - last_seen < IDLE: time.sleep(1)
    os._exit(0)
if "--auto-quit" in sys.argv: threading.Thread(target=auto_quit, daemon=True).start()

class S(http.server.ThreadingHTTPServer): daemon_threads = True
print(f"http://localhost:{PORT}", flush=True)
S((HOST, PORT), Clock).serve_forever()

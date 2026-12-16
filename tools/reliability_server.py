"""Local test fixture. No production workflow code depends on this process."""
import json
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

counts = Counter()
lock = Lock()


class Demo(BaseHTTPRequestHandler):
    def respond(self):
        if (self.command, self.path) not in (
            ("GET", "/retry"), ("GET", "/fail"), ("GET", "/slow"), ("POST", "/write")
        ):
            self.send_error(404)
            return
        key = (self.path, self.headers.get("Idempotency-Key"))
        with lock:
            counts[key] += 1
            attempt = counts[key]
            print(self.path, "request", attempt, flush=True)
        if self.path in ("/slow", "/write") and attempt == 1:
            time.sleep(9)
        failed = self.path == "/fail" and attempt <= 3 or self.path == "/retry" and attempt <= 2
        message = "Temporary failure" if failed else f"Request succeeded on attempt {attempt}"
        body = json.dumps({"message": message}).encode()
        try:
            self.send_response(503 if failed else 200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except ConnectionError:
            pass  # The interruption demonstration deliberately closes the client.

    do_GET = respond
    do_POST = respond

    def log_message(self, *args):
        pass  # Never print request headers, keys or arbitrary paths.


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8998), Demo) as server:
        print("Local reliability demo listening on 127.0.0.1:8998", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

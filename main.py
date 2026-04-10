import json
import mimetypes
import os
import pathlib
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote_plus
from jinja2 import Environment, FileSystemLoader, select_autoescape
from datetime import datetime

jinja_env = Environment(
    loader=FileSystemLoader("templates"), autoescape=select_autoescape()
)


class Storage:
    def __init__(self, filepath="storage/data.json"):
        self.filepath = filepath
        self.check_file_exists()

    def check_file_exists(self):
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        if not os.path.exists(self.filepath) or os.path.getsize(self.filepath) == 0:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump({}, f)

    def read(self):
        with open(self.filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def write(self, data):
        user_date_id = str(datetime.now())
        current_data = self.read()
        current_data[user_date_id] = data
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(current_data, f, indent=4)


class HttpHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        pr_url = urlparse(self.path)
        path = pr_url.path

        if path == "/":
            self._set_successful_response()
            self._render_html_template(filename="index.html")
        elif path == "/message":
            self._set_successful_response()
            self._render_html_template(filename="message.html")
        elif path == "/read":
            storage_data = Storage().read()
            self._set_successful_response()
            self._render_html_template(filename="read.html", data=storage_data)
        else:
            if pathlib.Path().joinpath(path[1:]).exists():
                self._send_static()
            else:
                self._set_404_response()

    def do_POST(self):
        content_length = int(self.headers["Content-Length"])
        post_data = self.rfile.read(content_length)
        data_parse = unquote_plus(post_data.decode("utf-8"))
        data_dict = {
            key: value for key, value in [el.split("=") for el in data_parse.split("&")]
        }

        if self.path == "/message":
            storage_data = Storage()
            storage_data.write(data_dict)
            self._set_redirect_response("/read")
        else:
            self._set_404_response()

    def _set_successful_response(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

    def _set_404_response(self):
        self.send_response(404)
        self.end_headers()
        self._render_html_template("error.html")

    def _set_redirect_response(self, location="/"):
        self.send_response(301)
        self.send_header("Location", location)
        self.end_headers()

    def _send_static(self):
        self.send_response(200)
        mt = mimetypes.guess_type(self.path)

        if mt:
            self.send_header("Content-type", mt[0])
        else:
            self.send_header("Content-type", "text/plain")
        self.end_headers()

        with open(f".{self.path}", "rb") as file:
            self.wfile.write(file.read())

    def _render_html_template(self, filename, data=None):
        template = jinja_env.get_template(filename)
        html_content = template.render(data=data)
        try:
            self.wfile.write(bytes(html_content, "utf-8"))
        except ConnectionAbortedError:
            pass


def run(server_class=HTTPServer, handler_class=HttpHandler, port=3000):
    server_address = ("", port)
    httpd = server_class(server_address, handler_class)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        httpd.server_close()


if __name__ == "__main__":
    run()

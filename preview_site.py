#!/usr/bin/env python3
"""Show dottalkpp.com on this machine as a merge to main would publish it.

    python preview_site.py            the files in this folder
    python preview_site.py 12         pull request 12, without switching branches
    python preview_site.py main       any branch on GitHub, by name

GitHub Pages publishes the repository root, so that is what is served here. A
pull request or branch is fetched and unpacked into a temporary folder that is
removed on exit; this folder's branch and files are not touched, and no code
from the pull request is run. Stop with Ctrl+C.
"""
import argparse
import filecmp
import functools
import http.server
import io
import os
import subprocess
import sys
import tarfile
import tempfile
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
GENERATED = "x64base-lean"


def git(*args):
    r = subprocess.run(["git", "-C", HERE] + list(args), capture_output=True)
    if r.returncode != 0:
        sys.exit("git {} failed:\n{}".format(args[0], r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


def fetch_into(what, folder):
    """Unpack a pull request (a number) or a branch (a name) and return its commit."""
    ref = "pull/{}/head".format(what) if what.isdigit() else "refs/heads/" + what
    git("fetch", "--quiet", "origin", ref)
    commit = git("rev-parse", "--short", "FETCH_HEAD").decode().strip()
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "FETCH_HEAD"))) as tar:
        tar.extractall(folder, filter="data")
    return commit


def not_copied(root):
    """Generated files whose copy in the root is missing or different."""
    out, gen = [], os.path.join(root, GENERATED)
    for dp, _, names in os.walk(gen):
        for name in names:
            rel = os.path.relpath(os.path.join(dp, name), gen)
            live = os.path.join(root, rel)
            if not os.path.isfile(live) or not filecmp.cmp(os.path.join(dp, name), live, shallow=False):
                out.append(rel.replace(os.sep, "/"))
    return sorted(out)


class Pages(http.server.SimpleHTTPRequestHandler):
    """Like GitHub Pages: a missing page shows 404.html. Never cached."""

    def send_error(self, code, message=None, explain=None):
        page = os.path.join(self.directory, "404.html")
        if code != 404 or not os.path.isfile(page):
            return super().send_error(code, message, explain)
        with open(page, "rb") as f:
            body = f.read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def serve(root, label, port, open_browser):
    stale = not_copied(root)
    if stale:
        print("WARNING: {} generated file(s) were not copied to the root, so a merge would".format(len(stale)))
        print("not publish them: {}".format(", ".join(stale)))
    handler = functools.partial(Pages, directory=root)
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError as e:
        sys.exit("Port {} is not available ({}). Try --port with another number.".format(port, e))
    url = "http://127.0.0.1:{}/".format(server.server_address[1])
    print("Showing {} at {}  (Ctrl+C stops it)".format(label, url), flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()


def main():
    ap = argparse.ArgumentParser(description="Preview dottalkpp.com before a merge.")
    ap.add_argument("what", nargs="?", help="pull request number or branch name; leave out for this folder")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    if a.what is None:
        branch = git("branch", "--show-current").decode().strip() or "a detached commit"
        return serve(HERE, "this folder ({})".format(branch), a.port, not a.no_browser)
    with tempfile.TemporaryDirectory(prefix="dottalkpp-preview-") as folder:
        commit = fetch_into(a.what, folder)
        name = "pull request " + a.what if a.what.isdigit() else "branch " + a.what
        serve(folder, "{} ({})".format(name, commit), a.port, not a.no_browser)


if __name__ == "__main__":
    main()

"""Loads the real extension in Chromium and Firefox and moves a real pointer over links.

Usage: browser_test.py <project folder>
"""

import http.server
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request

import websocket

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.abspath(sys.argv[1])
# Capital letters only: the page's own text has none, so every font request for
# one of them comes from the title.
TITLE = "ZQXJV KWGYU ZQXJV KWGYU ZQXJV KWGYU ZQXJV KWGYU"
LETTERS = {f"{ord(letter):x}" for letter in TITLE if letter != " "}


class Site:
    """A local web site that remembers which fonts were fetched."""

    def __init__(self):
        self.fonts = set()
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith("/font/"):
                    site.fonts.add(self.path.rsplit("/", 1)[1])
                    self.send_error(404)
                    return
                with open(os.path.join(HERE, "page.html"), "rb") as page:
                    body = page.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def page(self, link, page):
        return f"{self.address}/page?" + urllib.parse.urlencode({"link": link, "page": page, "title": TITLE})


class Browser:
    def __init__(self, name, command, log):
        self.name = name
        self.log = log
        with open(log, "wb") as output:
            self.process = subprocess.Popen(command, stdout=output, stderr=output)

    def until(self, ready):
        """Waits for a condition; gives up only when the browser is gone."""
        while True:
            result = ready()
            if result:
                return result
            if self.process.poll() is not None:
                with open(self.log, errors="replace") as log:
                    raise RuntimeError(f"{self.name} stopped:\n{log.read()}")
            time.sleep(0.05)

    def close(self):
        self.process.kill()
        self.process.wait()


class Chromium(Browser):
    def __init__(self, site):
        self.profile = tempfile.mkdtemp()
        os.mkdir(f"{self.profile}/Default")
        empty = {"children": [], "type": "folder"}
        with open(f"{self.profile}/Default/Bookmarks", "w") as bookmarks:
            json.dump({"version": 1, "roots": {
                "bookmark_bar": {"id": "1", "name": "Bookmarks bar", "type": "folder", "children": [
                    {"id": "4", "type": "url", "name": TITLE, "url": f"{site.address}/bookmarked"}]},
                "other": {"id": "2", "name": "Other bookmarks", **empty},
                "synced": {"id": "3", "name": "Mobile bookmarks", **empty},
            }}, bookmarks)
        folder = f"{SOURCE}/chrome"
        super().__init__("chromium", [
            "chromium", "--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--no-first-run",
            f"--user-data-dir={self.profile}", "--remote-debugging-port=0", "--remote-allow-origins=*",
            "--window-size=1000,700", f"--disable-extensions-except={folder}", f"--load-extension={folder}",
            "about:blank",
        ], f"{self.profile}/log")
        self.ids = 0
        port_file = f"{self.profile}/DevToolsActivePort"
        self.until(lambda: os.path.exists(port_file) and len(open(port_file).read().split()) == 2)
        port, path = open(port_file).read().split()
        self.socket = websocket.create_connection(f"ws://127.0.0.1:{port}{path}")
        self.page = self.attach(lambda t: t["type"] == "page")
        self.worker = self.attach(lambda t: t["type"] == "service_worker" and t["url"].endswith("/background.js"))
        # The debugger can attach before the browser has given the worker its extension functions.
        self.until(lambda: self.run(self.worker, "'chrome' in self && 'runtime' in chrome"))
        self.run(self.worker, "self.asked = []; chrome.runtime.onMessage.addListener((m) => { asked.push(m.url); }); 1")

    def attach(self, wanted):
        target = self.until(lambda: next(
            (t for t in self.send("Target.getTargets")["targetInfos"] if wanted(t)), None))
        return self.send("Target.attachToTarget", targetId=target["targetId"], flatten=True)["sessionId"]

    def send(self, method, session=None, **params):
        self.ids += 1
        message = {"id": self.ids, "method": method, "params": params}
        if session:
            message["sessionId"] = session
        self.socket.send(json.dumps(message))
        while True:
            answer = json.loads(self.socket.recv())
            if answer.get("id") == self.ids:
                if "error" in answer:
                    raise RuntimeError(f"{method}: {answer['error']}")
                return answer["result"]

    def run(self, session, script):
        answer = self.send("Runtime.evaluate", session, expression=script, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in answer:
            raise RuntimeError(json.dumps(answer["exceptionDetails"]))
        return answer["result"].get("value")

    def open(self, url):
        self.send("Page.navigate", self.page, url=url)
        self.until(lambda: self.run(
            self.page, f"location.href === {json.dumps(url)} && document.readyState === 'complete'"))

    def in_page(self, script):
        return self.run(self.page, script)

    def move(self, x, y):
        self.send("Input.dispatchMouseEvent", self.page, type="mouseMoved", x=x, y=y)

    def lookups(self):
        return self.run(self.worker, "asked")

    def title_shown(self):
        """Reads the page through the debugger, which sees into closed shadow roots."""
        def find(node):
            if TITLE in (node.get("nodeValue"), *node.get("attributes", [])) and node["nodeName"] in ("#text", "CANVAS"):
                return node
            children = node.get("children", []) + node.get("shadowRoots", [])
            return next(filter(None, map(find, children)), None)

        holder = find(self.send("DOM.getDocument", self.page, depth=-1, pierce=True)["root"])
        if not holder:
            return False
        try:
            model = self.send("DOM.getBoxModel", self.page, nodeId=holder["nodeId"])["model"]
        except RuntimeError:  # the node is not drawn
            return False
        return model["width"] > 0

    def screenshot(self):
        return self.send("Page.captureScreenshot", self.page)["data"]


class Firefox(Browser):
    """Speaks Marionette, the remote control built into Firefox."""

    def __init__(self, site):
        self.profile = tempfile.mkdtemp()
        with open(f"{self.profile}/user.js", "w") as prefs:
            prefs.write('user_pref("marionette.port", 0);\n')
            # The background page would otherwise be unloaded, and the lookup list with it.
            prefs.write('user_pref("extensions.background.idle.timeout", 3600000);\n')
        super().__init__("firefox", [
            "firefox-esr", "--headless", "--marionette", "--remote-allow-system-access", "--no-remote",
            "--width=1000", "--height=700", "--profile", self.profile, "about:blank",
        ], f"{self.profile}/log")
        port_file = f"{self.profile}/MarionetteActivePort"
        self.until(lambda: os.path.exists(port_file) and open(port_file).read().strip())
        self.socket = socket.create_connection(("127.0.0.1", int(open(port_file).read())))
        self.stream = self.socket.makefile("rb")
        self.ids = 0
        self.receive()
        self.send("WebDriver:NewSession", {})
        self.chrome("await PlacesUtils.bookmarks.insert({parentGuid: PlacesUtils.bookmarks.toolbarGuid,"
                    " url: args[0], title: args[1]});", f"{site.address}/bookmarked", TITLE)
        self.send("Addon:Install", {"path": SOURCE, "temporary": True})
        self.until(lambda: self.in_background("""
            if (!content.asked) {
                content.asked = [];
                const note = Cu.exportFunction((message) => { content.asked.push(message.url); }, content);
                content.wrappedJSObject.browser.runtime.onMessage.addListener(note);
            }
            return true;"""))

    def receive(self):
        length = b""
        while not length.endswith(b":"):
            byte = self.stream.read(1)
            if not byte:
                raise RuntimeError("firefox closed the connection")
            length += byte
        return json.loads(self.stream.read(int(length[:-1])))

    def send(self, method, params):
        self.ids += 1
        body = json.dumps([0, self.ids, method, params]).encode()
        self.socket.sendall(str(len(body)).encode() + b":" + body)
        _, _, error, result = self.receive()
        if error:
            raise RuntimeError(f"{method}: {json.dumps(error)}")
        return result

    def script(self, script, args=()):
        return self.send("WebDriver:ExecuteAsyncScript", {"script": script, "args": list(args), "sandbox": None})["value"]

    def chrome(self, body, *args):
        """Runs code in the browser itself, outside every page."""
        self.send("Marionette:SetContext", {"value": "chrome"})
        try:
            answer = self.script(
                "const done = arguments[arguments.length - 1]; const args = arguments;"
                f"(async () => {{ {body} }})().then((v) => done({{v}}), (e) => done({{e: String(e)}}));", args)
        finally:
            self.send("Marionette:SetContext", {"value": "content"})
        if "e" in answer:
            raise RuntimeError(answer["e"])
        return answer.get("v")

    def in_frame(self, browser, body):
        """Runs code beside a document with the browser's own rights."""
        frame = f"sendAsyncMessage('test', (() => {{ {body} }})());"
        return self.chrome("""
            const browser = await (async () => { %s })();
            if (!browser) return null;
            return new Promise((resolve) => {
                const mm = browser.messageManager;
                mm.addMessageListener("test", function heard(message) {
                    mm.removeMessageListener("test", heard);
                    resolve(message.data);
                });
                mm.loadFrameScript("data:," + encodeURIComponent(args[0]), false);
            });""" % browser, frame)

    def in_background(self, body):
        return self.in_frame("""
            const { extension } = WebExtensionPolicy.getByID("bookmark_tips@local");
            const view = [...extension.views].find((v) => v.viewType === "background");
            return view && view.xulBrowser;""", body)

    def open(self, url):
        self.send("WebDriver:Navigate", {"url": url})

    def in_page(self, script):
        return self.script(f"Promise.resolve({script}).then(arguments[arguments.length - 1]);")

    def move(self, x, y):
        self.send("WebDriver:PerformActions", {"actions": [{
            "type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"},
            "actions": [{"type": "pointerMove", "x": x, "y": y, "duration": 0}]}]})

    def lookups(self):
        return self.in_background("return content.asked;")

    def title_shown(self):
        return self.in_frame("return gBrowser.selectedBrowser;", """
            const search = (root) => [...root.querySelectorAll("*")].some((element) =>
                ((element.ariaLabel === %s || element.textContent === %s)
                    && element.checkVisibility() && element.getBoundingClientRect().width > 0)
                || (element.openOrClosedShadowRoot && search(element.openOrClosedShadowRoot)));
            return search(content.document);""" % (json.dumps(TITLE), json.dumps(TITLE)))

    def screenshot(self):
        return self.send("WebDriver:TakeScreenshot", {"full": False})["value"]


def test(kind):
    site = Site()
    name = kind.__name__.lower()
    results = []

    def check(ok, said, detail=""):
        results.append(ok)
        print(f"{name}: {'ok' if ok else 'FAIL'}: {said}{'' if ok else f' {detail}'}", flush=True)

    browser = None
    try:
        browser = kind(site)

        def hover(link, page):
            """Moves the real pointer onto the link and across it, the same way every time."""
            browser.move(5, 400)
            browser.open(site.page(link, page))
            browser.in_page("watch()")
            before = len(browser.lookups())
            blank = browser.screenshot()
            for step in range(20):
                browser.move(110 + 4 * step, 110 + step)
                time.sleep(0.05)
            asked = browser.lookups()[before:]
            check(asked == [f"{site.address}/{link}"], f"{page} page, {link} link: the real pointer starts one lookup", asked)
            # The name on the canvas, and a change on the screen.
            shown = browser.title_shown() and browser.screenshot() != blank
            unchanged = browser.screenshot() == blank
            seen = json.loads(browser.in_page("look()"))
            return shown, unchanged, seen

        browser.open(site.page("bookmarked", "plain"))
        browser.in_page("sendOwnEvents()")
        asked = browser.lookups()
        check(asked == [], f"{len(asked)} lookups after the page's own mouse events")

        for page in ("plain", "hostile"):
            site.fonts.clear()
            shown, _, marked = hover("bookmarked", page)
            check(shown, f"{page} page, bookmarked link: title shown")
            check(not site.fonts, f"{page} page: {'no page font' if not site.fonts else 'page fonts'} fetched", site.fonts)
            readable = [key for key in ("text", "html", "selected") if "ZQXJV" in marked[key].replace(TITLE, "ZQXJV")]
            check(not readable and not marked["found"], f"{page} page: its scripts cannot read the title", (readable, marked["found"]))
            check(len(marked["hosts"]) == 1 and marked["hosts"][0][1] is None,
                  f"{page} page: one host element, and its shadowRoot is null", marked["hosts"])

            _, unchanged, plain = hover("ordinary", page)
            check(unchanged, f"{page} page, ordinary link: nothing appears on the screen")
            differ = {key: (str(marked[key])[:150], str(plain.get(key))[:150])
                      for key in marked if marked[key] != plain.get(key)}
            check(not differ, f"{page} page: elements, attributes, sizes, mutation records, paint entries, "
                              "covering, text search and selection are the same for both links", differ)

        # Shows that the font check can see a fetch at all.
        browser.in_page("addControl()")
        browser.until(lambda: site.fonts == LETTERS)
        check(True, "the page's fonts are fetched for the same letters in the page's own text")

        browser.in_page("removeHost()")
        browser.move(5, 400)
        browser.move(130, 130)
        check(browser.in_page("extensionElements().length") == 1, "a removed host comes back for an ordinary link")
    except Exception:
        check(False, "the test ran to its end", traceback.format_exc())
    finally:
        if browser:
            browser.close()
    return all(results)


outcomes = {}
threads = [threading.Thread(target=lambda k=kind: outcomes.update({k: test(k)})) for kind in (Chromium, Firefox)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
sys.exit(0 if all(outcomes.values()) else 1)

"""Loads the real extension in Chromium and Firefox and moves a real pointer over links.

Usage: browser_test.py <project folder>
"""

import base64
import http.server
import io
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
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.abspath(sys.argv[1])
# Capital letters only: the page's own text has none, so every font request for
# one of them comes from the title.
TITLE = "ZQXJV KWGYU ZQXJV KWGYU ZQXJV KWGYU ZQXJV KWGYU"
LETTERS = {f"{ord(letter):x}" for letter in TITLE if letter != " "}


# Where the tooltip's corner is, from the pointer.
OFFSET = 15


def picture(shot):
    return Image.open(io.BytesIO(base64.b64decode(shot))).convert("RGB")


def count(image, wanted):
    return sum(number for number, colour in image.getcolors(image.width * image.height) if wanted(colour))


def dark(shot):
    """How many pixels have the tooltip's own dark colour."""
    return count(picture(shot), lambda colour: max(colour) < 80)


def tooltip(shot, blank):
    """The tooltip's corner, and how many light pixels its text has."""
    after = picture(shot)
    changed = ImageChops.difference(after, picture(blank)).getbbox()
    if not changed:
        return None, 0
    left, top, right, bottom = changed
    inside = after.crop((left + 3, top + 3, max(right - 3, left + 4), max(bottom - 3, top + 4)))
    return (left, top), count(inside, lambda colour: min(colour) > 200)


def near(corner, x, y):
    return corner is not None and abs(corner[0] - x - OFFSET) <= 1 and abs(corner[1] - y - OFFSET) <= 1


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
    manifest = "chrome/manifest.json"
    flags = ()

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
            *self.flags,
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


class DrawingChromium(Chromium):
    """Has the trial feature that lets a page draw elements into a canvas."""

    flags = ("--enable-blink-features=CanvasDrawElement",)


class Firefox(Browser):
    """Speaks Marionette, the remote control built into Firefox."""

    manifest = "manifest.json"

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


def soon(ready):
    """Gives the browser a few frames to act; the check that follows says whether it did."""
    for _ in range(40):
        if ready():
            return True
        time.sleep(0.05)
    return False


def compare_links(browser, site, check):
    """What a page can see is the same for a bookmarked link and an ordinary one."""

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
        # The name on the canvas, and light letters on the screen.
        shot = browser.screenshot()
        corner, light = tooltip(shot, blank)
        shown = browser.title_shown() and light > 200
        seen = json.loads(browser.in_page("look()"))
        return shown, shot == blank, (corner, light), seen

    browser.open(site.page("bookmarked", "plain"))
    browser.in_page("sendOwnEvents()")
    asked = browser.lookups()
    check(asked == [], f"{len(asked)} lookups after the page's own mouse events")

    for page in ("plain", "hostile"):
        site.fonts.clear()
        shown, _, drawn, marked = hover("bookmarked", page)
        check(shown, f"{page} page, bookmarked link: title shown", drawn)
        check(not site.fonts, f"{page} page: {'no page font' if not site.fonts else 'page fonts'} fetched", site.fonts)
        readable = [key for key in ("text", "html", "selected") if "ZQXJV" in marked[key].replace(TITLE, "ZQXJV")]
        check(not readable and not marked["found"], f"{page} page: its scripts cannot read the title", (readable, marked["found"]))
        check(len(marked["hosts"]) == 1 and marked["hosts"][0][1] is None,
              f"{page} page: one host element, and its shadowRoot is null", marked["hosts"])

        _, unchanged, _, plain = hover("ordinary", page)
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


def follow_pointer(browser, site, check):
    """The tooltip is beside the pointer, and goes when the pointer or the link does."""
    browser.move(5, 400)
    browser.open(site.page("bookmarked", "plain"))
    blank = browser.screenshot()

    def beside(x, y):
        return lambda: near(tooltip(browser.screenshot(), blank)[0], x, y)

    def corner():
        return tooltip(browser.screenshot(), blank)[0]

    browser.in_page("stopMoves(true, false)")
    browser.move(130, 130)
    check(soon(beside(130, 130)), "the tooltip is beside the pointer, on a page that stops every mousemove", corner())
    browser.in_page("stopMoves(false, true)")
    browser.move(160, 140)
    check(soon(beside(160, 140)), "it follows the pointer, on a page that stops mousemove at the document", corner())
    browser.in_page("sendOwnMove()")
    time.sleep(0.3)
    check(beside(160, 140)(), "a mousemove made by the page does not move it", corner())
    browser.move(5, 400)
    check(soon(lambda: browser.screenshot() == blank), "it is gone when the pointer leaves the link", corner())

    browser.move(130, 130)
    back = soon(lambda: dark(browser.screenshot()) > 1000)
    browser.in_page("removeLink()")
    check(back and soon(lambda: dark(browser.screenshot()) == 0), "it is gone when the page removes the link", dark(browser.screenshot()))

    browser.open(site.page("ordinary", "plain"))
    browser.in_page("showDrawing()")
    before = len(browser.lookups())
    browser.move(130, 330)
    shown = soon(browser.title_shown)
    asked = browser.lookups()[before:]
    check(shown and asked == [f"{site.address}/bookmarked"], "a link inside an SVG drawing shows its title", asked)


def draw_elements(browser, site, check):
    """A page that can draw elements into a canvas gets no pixel of the title."""

    def attack(way, repeat=False):
        browser.move(5, 400)
        browser.open(site.page("bookmarked", "plain"))
        browser.move(130, 130)
        shown = soon(lambda: dark(browser.screenshot()) > 1000)
        if not repeat:
            return shown, browser.in_page(f"drawElement({json.dumps(way)}, false)")
        browser.in_page(f"window.running = drawElement({json.dumps(way)}, true); 1")
        for _ in range(4):
            browser.move(5, 400)
            browser.move(130, 130)
            time.sleep(0.25)
        return shown, browser.in_page("running")

    _, pixels = attack("own box")
    check(pixels == 1600, "the page can draw a box of its own", pixels)
    for way in ("append", "moveBefore", "canvas as root", "page inside a root canvas"):
        shown, pixels = attack(way)
        check(shown and pixels == 0, f"{way}: {pixels} title pixels", shown)
    for way in ("append", "canvas as root"):
        shown, pixels = attack(way, repeat=True)
        check(shown and pixels == 0, f"{way}, under a moving pointer: {pixels} title pixels", shown)


def test(kind, name, parts):
    results = []

    def check(ok, said, detail=""):
        results.append(ok)
        print(f"{name}: {'ok' if ok else 'FAIL'}: {said}{'' if ok else f' {detail}'}", flush=True)

    browser = None
    try:
        with open(f"{SOURCE}/{kind.manifest}") as manifest:
            asked = {key: value for key, value in json.load(manifest).items() if "permissions" in key}
        check(asked == {"permissions": ["bookmarks"]}, f"{kind.manifest} asks for the bookmarks permission only", asked)
        site = Site()
        browser = kind(site)
        for part in parts:
            part(browser, site, check)
    except Exception:
        check(False, "the test ran to its end", traceback.format_exc())
    finally:
        if browser:
            browser.close()
    return all(results)


RUNS = {
    "chromium": (Chromium, (compare_links, follow_pointer)),
    "chromium with element drawing": (DrawingChromium, (draw_elements,)),
    "firefox": (Firefox, (compare_links, follow_pointer)),
}
outcomes = {}
threads = [threading.Thread(target=lambda n=name, r=run: outcomes.update({n: test(r[0], n, r[1])})) for name, run in RUNS.items()]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
# A run that died without an outcome is a failure too.
for name in RUNS.keys() - outcomes.keys():
    print(f"{name}: FAIL: no outcome", flush=True)
sys.exit(0 if all(outcomes.get(name) for name in RUNS) else 1)

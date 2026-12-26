/**
 * Chrome content script: shows a tooltip with the bookmark title when hovering
 * a bookmarked link.
 */

const DEBOUNCE_MS = 60;
const CURSOR_OFFSET = 15;
const EDGE_MARGIN = 10;
const TOOLTIP_HEIGHT = 24;
const PADDING = 5;
const MAX_TITLE_LENGTH = 500;

const normalizeUrl = (url) => {
	try {
		const urlObj = new URL(url);
		urlObj.search = "";
		return urlObj.href.replace(/\/$/, "");
	} catch (error) {
		return url;
	}
};

// An address of an SVG link is an object, and it can be relative.
const linkUrl = (link) => {
	if (typeof link.href === "string") return link.href;
	try {
		return new URL(link.href.baseVal, link.baseURI).href;
	} catch (error) {
		return "";
	}
};

// Also matches the older xlink:href of SVG links.
const findLink = (target) => (target.closest ? target.closest("a[*|href]") : null);

let hovering = false;
let shownTitle = null;

let bookmarkCheckTimer = null;
let lastHoveredUrl = "";
let displayedUrl = "";

let pointerX = 0;
let pointerY = 0;
let rafPending = false;

// Per-tab memoization: avoids repeat IPC for URLs we've already resolved this session.
// null stands for "known-not-bookmarked".
const lookupCache = new Map();

// The page must not learn which links are bookmarked. It can see the host element,
// and it can measure and search what is drawn, even inside a closed shadow root.
// So the host never changes, and the canvas appears, moves and is sized the same way
// for every hovered link. Only its pixels depend on the lookup. A page could read those
// by drawing the host into a canvas of its own, so nothing is drawn while the host is out
// of its place. Text in an element would be found by window.find and by paint timing.
const makeElement = (name, styles) => {
	// createElement makes a plain XML element in an SVG or XML document.
	const element = document.createElementNS("http://www.w3.org/1999/xhtml", name);
	for (const [property, value] of Object.entries({ all: "initial", ...styles })) {
		element.style.setProperty(property, value, "important");
	}
	return element;
};

const host = makeElement("div", {
	display: "block",
	position: "fixed",
	left: "0",
	top: "0",
	width: "0",
	height: "0",
	// Limits what the canvas can do to the layout of a page that traps fixed elements.
	contain: "size layout style",
	"pointer-events": "none",
	"user-select": "none",
	"z-index": "2147483647",
});
const canvas = makeElement("canvas", {
	display: "none",
	position: "absolute",
	left: `${EDGE_MARGIN}px`,
	top: "0",
	height: `${TOOLTIP_HEIGHT}px`,
	"font-family": "sans-serif",
	"pointer-events": "none",
	"user-select": "none",
});
canvas.setAttribute("role", "tooltip");
const context = canvas.getContext("2d");
host.attachShadow({ mode: "closed" }).append(canvas);

// The root element, not the body: the body can be missing, and pages replace it.
const hostInPlace = () => {
	const root = document.documentElement;
	return Boolean(root) && root.localName !== "canvas" && host.parentNode === root;
};

const hideTooltip = () => {
	hovering = false;
	shownTitle = null;
	displayedUrl = "";
	canvas.style.setProperty("display", "none", "important");
	// Setting the size also clears the canvas.
	canvas.width = 1;
	canvas.setAttribute("aria-label", "");
};

// Observers run before the browser paints, so a page that moves the host gets an empty one.
const hostObserver = new MutationObserver(() => {
	if (!hostInPlace()) hideTooltip();
});
hostObserver.observe(document, { childList: true });

const attachHost = () => {
	const root = document.documentElement;
	if (!root || root.localName === "canvas") return;
	if (host.parentNode !== root) root.append(host);
	// The page may have replaced the root. Observing the same one again changes nothing.
	hostObserver.observe(root, { childList: true });
};
attachHost();

let fitted = {};
const fitTitle = (title, maxWidth) => {
	if (fitted.title === title && fitted.maxWidth === maxWidth) return fitted.text;
	const fits = (text) => context.measureText(text).width <= maxWidth;
	let text = title.slice(0, MAX_TITLE_LENGTH);
	if (text !== title || !fits(text)) {
		let low = 0;
		let high = text.length;
		while (low < high) {
			const middle = Math.ceil((low + high) / 2);
			if (fits(`${text.slice(0, middle)}…`)) low = middle;
			else high = middle - 1;
		}
		text = `${text.slice(0, low)}…`;
	}
	fitted = { title, maxWidth, text };
	return text;
};

const draw = () => {
	rafPending = false;
	if (!hovering || !hostInPlace()) return;
	const width = Math.max(window.innerWidth - 2 * EDGE_MARGIN, 1);
	const top = Math.min(pointerY + CURSOR_OFFSET, window.innerHeight - TOOLTIP_HEIGHT - EDGE_MARGIN);
	const scale = window.devicePixelRatio || 1;
	canvas.style.setProperty("width", `${width}px`, "important");
	// A transform, because a change of left or top is reported to the page as a layout shift.
	canvas.style.setProperty("transform", `translateY(${top}px)`, "important");
	// Setting the size also clears the canvas.
	canvas.width = Math.round(width * scale);
	canvas.height = Math.round(TOOLTIP_HEIGHT * scale);
	context.scale(scale, scale);
	// An invisible dot: a canvas counts as painted content only once something is drawn
	// on it, and that must not happen for bookmarked links alone.
	context.fillStyle = "transparent";
	context.fillRect(0, 0, 1, 1);

	const title = shownTitle || "";
	canvas.setAttribute("aria-label", title);
	context.font = "12px sans-serif";
	context.direction = "ltr";
	context.textBaseline = "middle";
	const text = fitTitle(title, width - 2 * PADDING);
	if (!text) return;
	const boxWidth = context.measureText(text).width + 2 * PADDING;
	const left = Math.max(Math.min(pointerX + CURSOR_OFFSET - EDGE_MARGIN, width - boxWidth), 0);
	context.fillStyle = "#333";
	context.beginPath();
	context.roundRect(left, 0, boxWidth, TOOLTIP_HEIGHT, 4);
	context.fill();
	context.fillStyle = "#fff";
	context.fillText(text, left + PADDING, TOOLTIP_HEIGHT / 2);
};

const showTooltip = (title) => {
	if (!hostInPlace()) return;
	hovering = true;
	shownTitle = title;
	canvas.style.setProperty("display", "block", "important");
	draw();
};

// All on the window, in the capture phase: a page that stops these events further down
// must not leave the tooltip in the wrong place.
window.addEventListener(
	"mousemove",
	(event) => {
		if (!event.isTrusted) return;
		pointerX = event.clientX;
		pointerY = event.clientY;
		if (hovering && !rafPending) {
			rafPending = true;
			requestAnimationFrame(draw);
		}
	},
	{ passive: true, capture: true },
);

const checkBookmarks = (url) => {
	const key = normalizeUrl(url);
	if (lookupCache.has(key)) {
		return Promise.resolve(lookupCache.get(key));
	}
	return new Promise((resolve) => {
		try {
			chrome.runtime.sendMessage({ type: "checkBookmark", url: key }, (resp) => {
				if (chrome.runtime.lastError) {
					resolve(null);
					return;
				}
				const title = resp && resp.success && resp.title ? resp.title : null;
				lookupCache.set(key, title);
				resolve(title);
			});
		} catch (error) {
			resolve(null);
		}
	});
};

window.addEventListener(
	"mouseover",
	(event) => {
		// A page can make its own mouse events. Only the user's pointer may start a lookup.
		if (!event.isTrusted) return;
		attachHost();
		pointerX = event.clientX;
		pointerY = event.clientY;
		const link = findLink(event.target);
		const url = link ? linkUrl(link) : "";
		if (!url) {
			// The browser sends no mouseout for a link that the page removed.
			hideTooltip();
			lastHoveredUrl = "";
			clearTimeout(bookmarkCheckTimer);
			bookmarkCheckTimer = null;
			return;
		}

		if (url === displayedUrl) return; // already showing this link's tooltip
		if (url === lastHoveredUrl && bookmarkCheckTimer) return; // debounce already in flight

		// Another link can take the place of a removed one, again with no mouseout.
		if (url !== lastHoveredUrl) hideTooltip();
		lastHoveredUrl = url;
		if (bookmarkCheckTimer) clearTimeout(bookmarkCheckTimer);
		bookmarkCheckTimer = setTimeout(async () => {
			bookmarkCheckTimer = null;
			// Before the answer is known, so that the canvas appears for every link.
			showTooltip(null);
			const title = await checkBookmarks(url);
			// Guard against the user moving off this link while the lookup was in flight.
			if (lastHoveredUrl === url) {
				displayedUrl = url;
				showTooltip(title);
			}
		}, DEBOUNCE_MS);
	},
	true,
);

window.addEventListener(
	"mouseout",
	(event) => {
		if (!event.isTrusted) return;
		const link = findLink(event.target);
		if (!link || !link.contains(event.relatedTarget)) {
			hideTooltip();
			lastHoveredUrl = "";
		}
		if (bookmarkCheckTimer) {
			clearTimeout(bookmarkCheckTimer);
			bookmarkCheckTimer = null;
		}
	},
	true,
);

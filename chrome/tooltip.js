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
// for every hovered link. Only its pixels depend on the lookup, and no page can read
// those. Text in an element would be found by window.find and by paint timing.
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
const attachHost = () => {
	const root = document.documentElement;
	if (root && host.parentNode !== root) root.append(host);
};
attachHost();

const fitTitle = (title, maxWidth) => {
	let text = title.slice(0, MAX_TITLE_LENGTH);
	if (text === title && context.measureText(text).width <= maxWidth) return text;
	while (text && context.measureText(`${text}…`).width > maxWidth) text = text.slice(0, -1);
	return `${text}…`;
};

const draw = () => {
	rafPending = false;
	if (!hovering) return;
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
	hovering = true;
	shownTitle = title;
	canvas.style.setProperty("display", "block", "important");
	draw();
};

const hideTooltip = () => {
	if (!hovering) return;
	hovering = false;
	shownTitle = null;
	displayedUrl = "";
	canvas.style.setProperty("display", "none", "important");
};

document.addEventListener(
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
	{ passive: true },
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

document.addEventListener(
	"mouseover",
	(event) => {
		// A page can make its own mouse events. Only the user's pointer may start a lookup.
		if (!event.isTrusted) return;
		attachHost();
		const link = event.target.closest && event.target.closest("a[href]");
		if (!link) return;

		const url = link.href;
		if (url === displayedUrl) return; // already showing this link's tooltip
		if (url === lastHoveredUrl && bookmarkCheckTimer) return; // debounce already in flight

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

document.addEventListener(
	"mouseout",
	(event) => {
		if (!event.isTrusted) return;
		const link = event.target.closest && event.target.closest("a[href]");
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

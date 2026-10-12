/**
 * Chrome content script: shows a tooltip with the bookmark title when hovering
 * a bookmarked link.
 */

const DEBOUNCE_MS = 60;
const CURSOR_OFFSET = 15;
const EDGE_MARGIN = 10;

const normalizeUrl = (url) => {
	try {
		const urlObj = new URL(url);
		urlObj.search = "";
		return urlObj.href.replace(/\/$/, "");
	} catch (error) {
		return url;
	}
};

let tooltip = null;
let tooltipWidth = 0;
let tooltipHeight = 0;
let tooltipVisible = false;

let bookmarkCheckTimer = null;
let lastHoveredUrl = "";
let displayedUrl = "";

let pendingX = 0;
let pendingY = 0;
let rafPending = false;

// Per-tab memoization: avoids repeat IPC for URLs we've already resolved this session.
// null stands for "known-not-bookmarked".
const lookupCache = new Map();

const ensureTooltip = () => {
	if (tooltip) return tooltip;
	tooltip = document.createElement("div");
	Object.assign(tooltip.style, {
		pointerEvents: "none",
		position: "fixed",
		backgroundColor: "#333",
		color: "#fff",
		padding: "5px",
		borderRadius: "4px",
		fontSize: "12px",
		display: "none",
		zIndex: "2147483647",
		left: "0px",
		top: "0px",
	});
	document.body.appendChild(tooltip);
	return tooltip;
};

const showTooltip = (text) => {
	ensureTooltip();
	tooltip.textContent = text;
	tooltip.style.display = "block";
	// Read layout once per show; text is stable until the next showTooltip call,
	// so caching dimensions avoids a forced layout on every mousemove.
	tooltipWidth = tooltip.offsetWidth;
	tooltipHeight = tooltip.offsetHeight;
	tooltipVisible = true;
};

const hideTooltip = () => {
	if (!tooltip || !tooltipVisible) return;
	tooltip.style.display = "none";
	tooltipVisible = false;
	displayedUrl = "";
};

const positionTooltip = () => {
	rafPending = false;
	if (!tooltipVisible) return;
	const maxLeft = window.innerWidth - tooltipWidth - EDGE_MARGIN;
	const maxTop = window.innerHeight - tooltipHeight - EDGE_MARGIN;
	tooltip.style.left = `${Math.min(pendingX + CURSOR_OFFSET, maxLeft)}px`;
	tooltip.style.top = `${Math.min(pendingY + CURSOR_OFFSET, maxTop)}px`;
};

document.addEventListener(
	"mousemove",
	(event) => {
		if (!tooltipVisible) return;
		pendingX = event.clientX;
		pendingY = event.clientY;
		if (!rafPending) {
			rafPending = true;
			requestAnimationFrame(positionTooltip);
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
		const link = event.target.closest && event.target.closest("a[href]");
		if (!link) return;

		const url = link.href;
		if (url === displayedUrl) return; // already showing this link's tooltip
		if (url === lastHoveredUrl && bookmarkCheckTimer) return; // debounce already in flight

		lastHoveredUrl = url;
		if (bookmarkCheckTimer) clearTimeout(bookmarkCheckTimer);
		bookmarkCheckTimer = setTimeout(async () => {
			bookmarkCheckTimer = null;
			const title = await checkBookmarks(url);
			// Guard against the user moving off this link while the lookup was in flight.
			if (title && lastHoveredUrl === url) {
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
		if (!event.relatedTarget || !event.target.closest("a")) {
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

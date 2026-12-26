const normalizeUrl = (url) => {
	try {
		const urlObj = new URL(url);
		urlObj.search = "";
		return urlObj.href.replace(/\/$/, "");
	} catch (error) {
		return url;
	}
};

const buildCache = () =>
	new Promise((resolve) => {
		chrome.bookmarks.getTree((tree) => {
			const map = Object.create(null);
			const stack = tree.slice();
			while (stack.length) {
				const node = stack.pop();
				if (node.url) {
					map[normalizeUrl(node.url)] = node.title;
				}
				if (node.children) {
					for (const child of node.children) stack.push(child);
				}
			}
			resolve(map);
		});
	});

// Promise so lookups sent before the first getTree resolves will still wait for it.
// Rebuilt from scratch on any bookmark change — this also handles MV3 service-worker
// eviction, since top-level code runs each time the worker wakes.
let bookmarkMapPromise = buildCache();

const rebuild = () => {
	bookmarkMapPromise = buildCache();
};

chrome.bookmarks.onCreated.addListener(rebuild);
chrome.bookmarks.onRemoved.addListener(rebuild);
chrome.bookmarks.onChanged.addListener(rebuild);
chrome.bookmarks.onMoved.addListener(rebuild);

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
	if (!message || message.type !== "checkBookmark") return;
	const key = normalizeUrl(message.url);
	bookmarkMapPromise.then((map) => {
		sendResponse({ success: true, title: map[key] || null });
	});
	return true;
});

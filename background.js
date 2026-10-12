const normalizeUrl = (url) => {
	try {
		const urlObj = new URL(url);
		urlObj.search = "";
		return urlObj.href.replace(/\/$/, "");
	} catch (error) {
		return url;
	}
};

const buildCache = async () => {
	const tree = await browser.bookmarks.getTree();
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
	return map;
};

// Promise so lookups sent before the first getTree resolves will still wait for it.
// Rebuilt from scratch on any bookmark change — this also handles MV3 event-page
// unloading, since top-level code runs each time the background page wakes.
let bookmarkMapPromise = buildCache();

const rebuild = () => {
	bookmarkMapPromise = buildCache();
};

browser.bookmarks.onCreated.addListener(rebuild);
browser.bookmarks.onRemoved.addListener(rebuild);
browser.bookmarks.onChanged.addListener(rebuild);
browser.bookmarks.onMoved.addListener(rebuild);

browser.runtime.onMessage.addListener((message) => {
	if (!message || message.type !== "checkBookmark") return;
	const key = normalizeUrl(message.url);
	return bookmarkMapPromise.then((map) => ({ success: true, title: map[key] || null }));
});

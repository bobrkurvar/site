const MIN_QUERY_LENGTH = 3;
const MAX_QUERY_LENGTH = 200;
const DEBOUNCE_MS = 300;
const IDLE_TIMEOUT_MS = 30_000;

const search = document.querySelector(".catalog-search");
const input = search.querySelector(".catalog-search-input");
const submit = search.querySelector(".catalog-search-submit");
const panel = search.querySelector(".catalog-search-suggestions");
const results = search.querySelector(".catalog-search-results");
const status = search.querySelector(".catalog-search-status");
const categoryTemplate = document.getElementById("catalog-search-category-template");
const collectionTemplate = document.getElementById("catalog-search-collection-template");
const tileTemplate = document.getElementById("catalog-search-tile-template");

let socket = null;
let closingConnection = null;
let debounceTimer;
let idleTimer;
let queuedRequest = null;
let sentRequest = null;
let revision = 0;
let showSuggestions = false;

function fillLink(row, item, pattern) {
    row.querySelector(".catalog-search-link").href = item.url;
    const name = row.querySelector(".catalog-search-name");
    let offset = 0;

    for (const match of item.name.matchAll(pattern)) {
        const mark = document.createElement("mark");
        mark.textContent = match[0];
        name.append(item.name.slice(offset, match.index), mark);
        offset = match.index + match[0].length;
    }

    name.append(item.name.slice(offset));
}

function renderSuggestions(suggestions, query) {
    results.replaceChildren();
    status.hidden = suggestions.length > 0;
    status.textContent = status.hidden ? "" : "Ничего не найдено";
    panel.hidden = false;

    const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pattern = new RegExp(escaped, "giu");
    const fragment = document.createDocumentFragment();

    for (const { category, collections, tiles } of suggestions) {
        const group = categoryTemplate.content.firstElementChild.cloneNode(true);
        fillLink(group, category, pattern);

        const collectionList = group.querySelector(".catalog-search-collections");
        for (const collection of collections) {
            const row = collectionTemplate.content.firstElementChild.cloneNode(true);
            fillLink(row, collection, pattern);
            collectionList.append(row);
        }

        const tileList = group.querySelector(".catalog-search-tiles");
        for (const tile of tiles) {
            const row = tileTemplate.content.firstElementChild.cloneNode(true);
            fillLink(row, tile, pattern);
            tileList.append(row);
        }

        fragment.append(group);
    }

    results.append(fragment);
}

function showConnectionError() {
    if (!showSuggestions) return;

    results.replaceChildren();
    status.hidden = false;
    status.textContent = "Не удалось подключиться к поиску";
    panel.hidden = false;
}

function dismissSuggestions() {
    clearTimeout(debounceTimer);
    queuedRequest = null;
    showSuggestions = false;
    panel.hidden = true;
    results.replaceChildren();
    status.hidden = true;
    status.textContent = "";
}

function closeConnection() {
    clearTimeout(idleTimer);
    if (socket?.readyState === WebSocket.OPEN ||
        socket?.readyState === WebSocket.CONNECTING) {
        closingConnection = socket;
        socket.close(1000);
    }
}

function sendQueuedRequest() {
    if (!queuedRequest || sentRequest) return;

    if (!socket) {
        openConnection();
    } else if (socket.readyState === WebSocket.OPEN) {
        sentRequest = queuedRequest;
        queuedRequest = null;
        socket.send(sentRequest.query);
    }
}

function openConnection() {
    const url = new URL("/ws/search", window.location.href);
    url.protocol = window.location.protocol === "https:" ? "wss:" : "ws:";

    let connection;
    try {
        connection = new WebSocket(url);
    } catch {
        queuedRequest = null;
        showConnectionError();
        return;
    }

    socket = connection;
    connection.addEventListener("open", sendQueuedRequest);
    connection.addEventListener("message", (event) => {
        if (connection.readyState !== WebSocket.OPEN) return;

        const request = sentRequest;
        sentRequest = null;
        const { query, suggestions } = JSON.parse(event.data);
        if (showSuggestions && request?.revision === revision &&
            query === request.query && query === input.value.trim()) {
            renderSuggestions(suggestions, query);
        }
        sendQueuedRequest();
    });

    let failed = false;
    connection.addEventListener("error", () => {
        failed = true;
    });
    connection.addEventListener("close", (event) => {
        const closedByClient = closingConnection === connection;
        closingConnection = null;
        socket = null;
        sentRequest = null;

        if (!closedByClient && (failed || (event.code !== 1000 && event.code !== 1001))) {
            queuedRequest = null;
            showConnectionError();
            return;
        }

        // A new input may have finished debouncing while the socket was closing.
        sendQueuedRequest();
    });
}

function handleInput() {
    revision += 1;
    dismissSuggestions();

    const query = input.value.trim();
    submit.hidden = !query;
    if (!query) {
        closeConnection();
        return;
    }

    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => {
        queuedRequest = null;
        closeConnection();
    }, IDLE_TIMEOUT_MS);

    const length = Array.from(query).length;
    if (length < MIN_QUERY_LENGTH || length > MAX_QUERY_LENGTH) return;

    showSuggestions = true;
    const request = { query, revision };
    debounceTimer = setTimeout(() => {
        queuedRequest = request;
        sendQueuedRequest();
    }, DEBOUNCE_MS);
}

input.addEventListener("input", handleInput);
window.addEventListener("pageshow", () => {
    submit.hidden = !input.value.trim();
});
document.addEventListener("click", (event) => {
    if (!search.contains(event.target)) dismissSuggestions();
});
search.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && showSuggestions) {
        event.preventDefault();
        dismissSuggestions();
        input.focus();
    }
});
window.addEventListener("pagehide", () => {
    dismissSuggestions();
    closeConnection();
});

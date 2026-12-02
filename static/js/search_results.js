document.querySelector(".catalog-search-page").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-search-more]");
    if (!button || button.disabled) return;

    const list = button.closest("[data-search-list]");
    const grid = list.querySelector("[data-search-grid]");
    const error = list.querySelector("[data-search-error]");
    button.disabled = true;
    error.hidden = true;

    try {
        const response = await fetch(button.dataset.searchMore);
        if (!response.ok) throw new Error("Could not load search cards");

        const fragment = new DOMParser().parseFromString(await response.text(), "text/html");
        const nextGrid = fragment.querySelector("[data-search-grid]");
        if (!nextGrid) throw new Error("Missing search cards");

        grid.append(...nextGrid.children);
        const next = fragment.querySelector("[data-search-more]");
        if (next) {
            button.dataset.searchMore = next.dataset.searchMore;
        } else {
            button.remove();
        }
    } catch {
        error.textContent = "Не удалось загрузить результаты. Попробуйте ещё раз.";
        error.hidden = false;
    } finally {
        button.disabled = false;
    }
});

# 🗄️ Server Caches {: #server-caches }

LibreFolio keeps recent provider answers and computed results in memory.

**Where:** **Global Settings › Memory › Cache Status**, at the end of the category. The panel lists each cache with **Size / Max** and **TTL** (how long an entry is kept). Click a column header to sort; **Refresh** updates the numbers.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="The Cache Status panel: each cache with its size against its maximum, its lifetime and a Clear button, under Refresh and Clear all">
</div>

The panel shows its numbers even with the tab locked. With the tab unlocked, **Clear** empties one cache and **Clear all** all of them, to force fresh data without a restart. A restart empties every cache too.

!!! warning "Clearing a cache slows down the next fetch"

    Both actions ask for confirmation first. After a clear, the next request for that data goes back to the providers: expect a slowdown similar to a server restart until the caches fill up again.

??? note "🧵 Several workers — when the server runs with `--workers`"

    Each worker process has its own caches. The panel shows and clears those of the worker that answered; restart the server to empty them all.

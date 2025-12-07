// DOM elements
const bookSelect = document.getElementById("book-select");
const recommendBtn = document.getElementById("recommend-btn");
const mlStatus = document.getElementById("ml-status");
const recommendationsList = document.getElementById("recommendations-list");

const searchInput = document.getElementById("search-input");
const searchBtn = document.getElementById("search-btn");
const searchStatus = document.getElementById("search-status");
const booksGrid = document.getElementById("books-grid");

// ------------------------------
// Load book list for dropdown
// ------------------------------
async function loadBooks() {
    mlStatus.textContent = "Loading books from server...";
    try {
        const res = await fetch("/api/books");
        const data = await res.json();
        const books = data.books || [];

        bookSelect.innerHTML = "";
        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "Select a book...";
        placeholder.disabled = true;
        placeholder.selected = true;
        bookSelect.appendChild(placeholder);

        books.forEach((title) => {
            const opt = document.createElement("option");
            opt.value = title;
            opt.textContent = title;
            bookSelect.appendChild(opt);
        });

        mlStatus.textContent = `Loaded ${books.length} books.`;
    } catch (err) {
        console.error(err);
        mlStatus.textContent = "Failed to load books. Please refresh.";
    }
}

// ------------------------------
// Handle "Recommend Similar Books"
// ------------------------------
recommendBtn.addEventListener("click", async () => {
    const selected = bookSelect.value;
    if (!selected) {
        mlStatus.textContent = "Please select a book first.";
        return;
    }

    mlStatus.textContent = "Finding recommendations...";
    recommendationsList.innerHTML = "";
    recommendBtn.disabled = true;

    try {
        const res = await fetch("/api/recommend", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ book_name: selected }),
        });

        const data = await res.json();

        if (!res.ok) {
            mlStatus.textContent = data.error || "Something went wrong.";
            recommendBtn.disabled = false;
            return;
        }

        mlStatus.textContent = `Books similar to "${selected}":`;
        data.recommendations.forEach((book, index) => {
            const li = document.createElement("li");
            li.textContent = `${index + 1}. ${book}`;
            recommendationsList.appendChild(li);
        });
    } catch (err) {
        console.error(err);
        mlStatus.textContent = "Error fetching recommendations.";
    } finally {
        recommendBtn.disabled = false;
    }
});

// ------------------------------
// Handle Google Books search
// ------------------------------
searchBtn.addEventListener("click", async () => {
    const query = searchInput.value.trim();
    if (!query) {
        searchStatus.textContent = "Please enter a query.";
        return;
    }

    searchStatus.textContent = "Fetching recommendations...";
    booksGrid.innerHTML = "";
    searchBtn.disabled = true;

    try {
        const res = await fetch(`/api/google_books?q=${encodeURIComponent(query)}`);
        const data = await res.json();
        const books = data.books || [];

        if (!books.length) {
            searchStatus.textContent = "No books found. Try another keyword.";
            searchBtn.disabled = false;
            return;
        }

        searchStatus.textContent = `Found ${books.length} books for "${query}":`;

        books.slice(0, 12).forEach((book) => {
            const card = document.createElement("div");
            card.className = "book-card";

            if (book.thumbnail) {
                const img = document.createElement("img");
                img.src = book.thumbnail;
                img.alt = book.title;
                card.appendChild(img);
            }

            const titleEl = document.createElement("div");
            titleEl.className = "book-title";
            titleEl.textContent = book.title;
            card.appendChild(titleEl);

            const authorsEl = document.createElement("div");
            authorsEl.className = "book-authors";
            authorsEl.textContent = `👩‍💼 ${book.authors}`;
            card.appendChild(authorsEl);

            const descEl = document.createElement("div");
            descEl.className = "book-desc";
            descEl.textContent =
                (book.description || "No description available.").slice(0, 150) + "...";
            card.appendChild(descEl);

            const linkEl = document.createElement("a");
            linkEl.className = "book-link";
            linkEl.href = book.info_link || "#";
            linkEl.target = "_blank";
            linkEl.rel = "noopener noreferrer";
            linkEl.textContent = "View on Google Books →";
            card.appendChild(linkEl);

            booksGrid.appendChild(card);
        });
    } catch (err) {
        console.error(err);
        searchStatus.textContent = "Error fetching books.";
    } finally {
        searchBtn.disabled = false;
    }
});

// Load books on page load
document.addEventListener("DOMContentLoaded", loadBooks);

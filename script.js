
// Get HTML elements
const addBookBtn = document.getElementById("addBookBtn");
const bookForm = document.getElementById("bookForm");
const saveBookBtn = document.getElementById("saveBookBtn");
const cancelBookBtn = document.getElementById("cancelBookBtn");
const bookGrid = document.getElementById("books");
const searchInput = document.getElementById("searchInput");

// Get form inputs
const bookTitle = document.getElementById("bookTitle");
const bookAuthor = document.getElementById("bookAuthor");
const bookCategory = document.getElementById("bookCategory");

// Default books
const defaultBooks = [
    {
        id: 1,
        title: "The Alchemist",
        author: "Paulo Coelho",
        category: "Fiction",
        available: true
    },
    {
        id: 2,
        title: "Atomic Habits",
        author: "James Clear",
        category: "Self Help",
        available: true
    },
    {
        id: 3,
        title: "Wings of Fire",
        author: "A.P.J. Abdul Kalam",
        category: "Biography",
        available: false
    },
    {
        id: 4,
        title: "Rich Dad Poor Dad",
        author: "Robert Kiyosaki",
        category: "Finance",
        available: true
    }
];

// Load books from Local Storage
let books = JSON.parse(localStorage.getItem("libraryBooks"));

if (books === null) {
    books = defaultBooks;
    saveBooks();
}

// Save books
function saveBooks() {
    localStorage.setItem("libraryBooks", JSON.stringify(books));
}

// Display books
function displayBooks(bookList = books) {

    bookGrid.innerHTML = "";

    if (bookList.length === 0) {
        bookGrid.innerHTML = "<p>No books found.</p>";
        return;
    }

    bookList.forEach(function(book) {

        const bookCard = document.createElement("div");
        bookCard.className = "book-card";

        bookCard.innerHTML = `
            <h3>${book.title}</h3>
            <p><strong>Author:</strong> ${book.author}</p>
            <p><strong>Category:</strong> ${book.category}</p>
            <p class="${book.available ? 'available' : ''}">
                ${book.available ? 'Available' : 'Borrowed'}
            </p>
            <button class="delete-btn" onclick="deleteBook(${book.id})">
                Delete Book
            </button>
        `;

        bookGrid.appendChild(bookCard);

    });
}

// Show add book form
addBookBtn.addEventListener("click", function() {
    bookForm.classList.remove("hidden");
});

// Hide add book form
cancelBookBtn.addEventListener("click", function() {
    bookForm.classList.add("hidden");
});

// Add a new book
saveBookBtn.addEventListener("click", function() {

    const title = bookTitle.value.trim();
    const author = bookAuthor.value.trim();
    const category = bookCategory.value.trim();

    if (title === "" || author === "" || category === "") {
        alert("Please fill in all fields.");
        return;
    }

    const newBook = {
        id: Date.now(),
        title: title,
        author: author,
        category: category,
        available: true
    };

    books.push(newBook);

    saveBooks();
    displayBooks();

    bookTitle.value = "";
    bookAuthor.value = "";
    bookCategory.value = "";

    bookForm.classList.add("hidden");

    alert("Book added successfully!");
});

// Delete a book
function deleteBook(id) {

    const confirmDelete = confirm("Are you sure you want to delete this book?");

    if (confirmDelete) {
        books = books.filter(function(book) {
            return book.id !== id;
        });

        saveBooks();
        displayBooks();
    }
}

// Search books
searchInput.addEventListener("input", function() {

    const searchText = searchInput.value.toLowerCase();

    const filteredBooks = books.filter(function(book) {

        return book.title.toLowerCase().includes(searchText) ||
               book.author.toLowerCase().includes(searchText);

    });

    displayBooks(filteredBooks);
});

// Display books when website loads
displayBooks();

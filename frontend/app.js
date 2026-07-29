// STATE MANAGEMENT
const state = {
    token: localStorage.getItem('token') || null,
    currentUser: null,
    books: [],
    borrowRecords: [],
    users: [],
    notifications: [],
    currentView: 'home'
};

// Target FastAPI backend server port 8000 automatically, even if opened via VS Code Live Server (port 5500)
const API_BASE = (window.location.port === '8000')
    ? window.location.origin
    : 'http://127.0.0.1:8000';

// INITIALIZE APPLICATION

document.addEventListener('DOMContentLoaded', () => {
    initViewRouter();
    initAuthListeners();
    initBookListeners();
    initBorrowListeners();
    initMemberListeners();
    initModalClosers();

    // Check if user has active session
    if (state.token) {
        fetchCurrentUser();
    } else {
        updateAuthUI();
        navigateTo('home');
    }
});

// ROUTING / VIEW SWITCHER
function initViewRouter() {
    // Nav links
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const target = link.getAttribute('data-target');
            if (target) navigateTo(target);
        });
    });

    // Home view card links
    document.getElementById('home-manage-books').addEventListener('click', () => navigateTo('books'));
    document.getElementById('home-manage-records').addEventListener('click', () => navigateTo('borrow'));

    // Logo link
    document.getElementById('nav-logo').addEventListener('click', () => navigateTo('home'));
}

function navigateTo(viewName) {
    // Route guard checks
    if ((viewName === 'borrow' || viewName === 'reports') && !state.currentUser) {
        showToast('Please login to access this section.', 'warning');
        navigateTo('login');
        return;
    }
    if (viewName === 'reports' && state.currentUser.role !== 'librarian') {
        showToast('Access restricted to librarians.', 'error');
        navigateTo('home');
        return;
    }

    state.currentView = viewName;

    // Update active tab styling
    document.querySelectorAll('.nav-link').forEach(link => {
        if (link.getAttribute('data-target') === viewName) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // Display active view
    document.querySelectorAll('.view-section').forEach(sec => {
        sec.classList.remove('active-view');
    });

    const targetSection = document.getElementById(`view-${viewName}`);
    if (targetSection) {
        targetSection.classList.add('active-view');
    }

    // Trigger specific page load actions
    if (viewName === 'books') loadBooks();
    if (viewName === 'borrow') loadBorrowRecords();
    if (viewName === 'reports') loadReportsData();
}

// API CLIENT IMPLEMENTATION
async function apiRequest(endpoint, method = 'GET', body = null, isAuthForm = false) {
    const headers = {};

    // Set Authorization header if logged in
    if (state.token) {
        headers['Authorization'] = `Bearer ${state.token}`;
    }

    let options = { method, headers };

    if (body) {
        if (isAuthForm) {
            headers['Content-Type'] = 'application/x-www-form-urlencoded';
            options.body = body;
        } else {
            headers['Content-Type'] = 'application/json';
            options.body = JSON.stringify(body);
        }
    }

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        if (response.status === 401 && state.token) {
            // Token expired or invalid: force logout
            handleLogout();
            showToast('Session expired. Please login again.', 'error');
            return null;
        }

        const text = await response.text();
        let data = {};
        if (text) {
            try {
                data = JSON.parse(text);
            } catch (e) {
                data = { detail: text.substring(0, 100) || 'Invalid response format from server' };
            }
        }

        if (!response.ok) {
            let errorMsg = 'Something went wrong';
            if (typeof data.detail === 'string') {
                errorMsg = data.detail;
            } else if (Array.isArray(data.detail)) {
                errorMsg = data.detail.map(d => (d.msg ? `${d.loc ? d.loc.join('.') + ': ' : ''}${d.msg}` : JSON.stringify(d))).join(', ');
            } else if (data.detail && typeof data.detail === 'object') {
                errorMsg = JSON.stringify(data.detail);
            } else if (data.message) {
                errorMsg = data.message;
            }
            throw new Error(errorMsg);
        }
        return data;
    } catch (err) {
        showToast(err.message || 'Unable to connect to server', 'error');
        console.error('API Error:', err);
        return null;
    }
}

// AUTHENTICATION LOGIC
function initAuthListeners() {
    // Show login view buttons
    document.getElementById('btn-show-login').addEventListener('click', () => navigateTo('login'));
    document.getElementById('link-show-register').addEventListener('click', (e) => {
        e.preventDefault();
        navigateTo('register');
    });
    document.getElementById('link-show-login').addEventListener('click', (e) => {
        e.preventDefault();
        navigateTo('login');
    });

    // Login tab switcher (customer vs librarian)
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            const role = tab.getAttribute('data-role');
            const titleText = document.getElementById('auth-title-text');
            const registerPrompt = document.getElementById('register-prompt');

            if (role === 'librarian') {
                titleText.textContent = 'Librarian Authentication';
                registerPrompt.style.visibility = 'hidden'; // Librarians cannot self-register in this demo UI
            } else {
                titleText.textContent = 'Member Authentication';
                registerPrompt.style.visibility = 'visible';
            }
        });
    });

    // Login form submit
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;

        // OAuth2 password flow expects form urlencoded data
        const bodyParams = new URLSearchParams();
        bodyParams.append('username', username);
        bodyParams.append('password', password);

        const data = await apiRequest('/api/auth/login', 'POST', bodyParams.toString(), true);
        if (data) {
            state.token = data.access_token;
            state.currentUser = data.user;
            localStorage.setItem('token', state.token);

            showToast(`Welcome back, ${state.currentUser.full_name}!`, 'success');
            updateAuthUI();
            startNotificationPoll();
            navigateTo('home');
        }
    });

    // Register form submit
    document.getElementById('register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const full_name = document.getElementById('reg-fullname').value;
        const phone = document.getElementById('reg-phone').value;
        const username = document.getElementById('reg-username').value;
        const email = document.getElementById('reg-email').value;
        const password = document.getElementById('reg-password').value;

        const body = { email, username, password, full_name, phone, role: 'customer' };
        const data = await apiRequest('/api/auth/register', 'POST', body);
        if (data) {
            showToast('Account created successfully! Please login.', 'success');
            // Reset form
            document.getElementById('register-form').reset();
            navigateTo('login');
        }
    });
}

async function fetchCurrentUser() {
    const data = await apiRequest('/api/auth/me');
    if (data) {
        state.currentUser = data;
        updateAuthUI();
        startNotificationPoll();

        // If current view was login/register, send them home
        if (state.currentView === 'login' || state.currentView === 'register') {
            navigateTo('home');
        } else {
            navigateTo(state.currentView);
        }
    } else {
        handleLogout();
    }
}

function updateAuthUI() {
    const btnArea = document.getElementById('auth-btn-area');
    const reportsLink = document.getElementById('nav-reports-link');
    const borrowLink = document.getElementById('nav-borrow-link');
    const notifBell = document.getElementById('notif-bell');

    if (state.currentUser) {
        // User logged in: Show Avatar and dropdown
        btnArea.innerHTML = `
            <div class="user-profile-btn" id="btn-user-dropdown" title="Click to Logout">
                <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                    <circle cx="12" cy="7" r="4"></circle>
                </svg>
                <span>${state.currentUser.full_name} (${state.currentUser.role})</span>
            </div>
        `;

        // Bind Logout to avatar button
        document.getElementById('btn-user-dropdown').addEventListener('click', () => {
            if (confirm('Are you sure you want to logout?')) {
                handleLogout();
                showToast('Logged out successfully.', 'success');
            }
        });

        // Show/hide navigation options
        borrowLink.style.display = 'block';
        if (state.currentUser.role === 'librarian') {
            reportsLink.style.display = 'block';
            document.getElementById('btn-add-book').style.display = 'inline-flex';
        } else {
            reportsLink.style.display = 'none';
            document.getElementById('btn-add-book').style.display = 'none';
        }

        notifBell.style.display = 'block';
    } else {
        // Logged out
        btnArea.innerHTML = `
            <button class="login-btn" id="btn-show-login">
                <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                    <circle cx="12" cy="7" r="4"></circle>
                </svg>
                <span>Login</span>
            </button>
        `;
        document.getElementById('btn-show-login').addEventListener('click', () => navigateTo('login'));

        reportsLink.style.display = 'none';
        borrowLink.style.display = 'none';
        notifBell.style.display = 'none';
    }
}

function handleLogout() {
    state.token = null;
    state.currentUser = null;
    state.notifications = [];
    localStorage.removeItem('token');
    updateAuthUI();
    stopNotificationPoll();
    navigateTo('home');
}

// =========================================================================
// BOOKS MODULE
// =========================================================================
function initBookListeners() {
    // Open modal to add book
    document.getElementById('btn-add-book').addEventListener('click', () => {
        document.getElementById('book-id').value = '';
        document.getElementById('book-form').reset();
        document.getElementById('book-modal-title').textContent = 'Add New Book';
        openModal('modal-book');
    });

    // Form submit for books (insert or update)
    document.getElementById('book-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('book-id').value;
        const title = document.getElementById('book-title').value;
        const author = document.getElementById('book-author').value;
        const subject = document.getElementById('book-subject').value;
        const copies = parseInt(document.getElementById('book-copies').value);

        const body = { title, author, subject, copies };
        let data;

        if (id) {
            // Update
            data = await apiRequest(`/api/books/${id}`, 'PUT', body);
        } else {
            // Create
            data = await apiRequest('/api/books', 'POST', body);
        }

        if (data) {
            closeModal('modal-book');
            showToast(id ? 'Book updated successfully' : 'Book added successfully', 'success');
            loadBooks();
        }
    });

    // Instant search input keyup filter
    document.getElementById('books-search').addEventListener('keyup', (e) => {
        const query = e.target.value;
        loadBooks(query);
    });
}

async function loadBooks(query = '') {
    const endpoint = query ? `/api/books?query=${encodeURIComponent(query)}` : '/api/books';
    const data = await apiRequest(endpoint);
    if (data) {
        state.books = data;
        renderBooksTable();
    }
}

function renderBooksTable() {
    const tbody = document.getElementById('books-table-body');
    const emptyState = document.getElementById('books-empty-state');

    tbody.innerHTML = '';

    if (state.books.length === 0) {
        emptyState.style.display = 'block';
        return;
    }
    emptyState.style.display = 'none';

    state.books.forEach(book => {
        const tr = document.createElement('tr');

        const isAvailable = book.available_copies > 0;
        const statusClass = isAvailable ? 'success' : 'danger';
        const statusText = isAvailable ? 'Available' : 'Out of stock';

        // Actions cell setup based on user roles
        let actionsHtml = '';

        if (state.currentUser) {
            if (state.currentUser.role === 'librarian') {
                actionsHtml = `
                    <button class="action-link-btn font-green edit-book" data-id="${book.id}" title="Edit Book">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9"></path><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path></svg>
                        Edit
                    </button>
                    <button class="action-link-btn delete delete-book" data-id="${book.id}" title="Delete Book">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path><line x1="10" y1="11" x2="10" y2="17"></line><line x1="14" y1="11" x2="14" y2="17"></line></svg>
                        Delete
                    </button>
                `;
            } else {
                // Customer checkout / hold
                if (isAvailable) {
                    actionsHtml = `
                        <button class="action-link-btn borrow checkout-book-btn" data-id="${book.id}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>
                            Borrow
                        </button>
                    `;
                } else {
                    actionsHtml = `
                        <button class="action-link-btn font-green reserve-book-btn" data-id="${book.id}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                            Reserve Hold
                        </button>
                    `;
                }
            }
        } else {
            actionsHtml = `<span class="text-muted">Login to borrow</span>`;
        }

        tr.innerHTML = `
            <td class="book-title-cell">${book.title}</td>
            <td>${book.author}</td>
            <td>${book.subject}</td>
            <td>${book.copies}</td>
            <td><span class="status-pill ${statusClass}">${statusText}</span></td>
            <td class="align-right">${actionsHtml}</td>
        `;

        tbody.appendChild(tr);
    });

    // Attach listeners dynamically to actions
    document.querySelectorAll('.edit-book').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const id = btn.getAttribute('data-id');
            const book = state.books.find(b => b.id === id);
            if (book) {
                document.getElementById('book-id').value = book.id;
                document.getElementById('book-title').value = book.title;
                document.getElementById('book-author').value = book.author;
                document.getElementById('book-subject').value = book.subject;
                document.getElementById('book-copies').value = book.copies;
                document.getElementById('book-modal-title').textContent = 'Modify Book Entry';
                openModal('modal-book');
            }
        });
    });

    document.querySelectorAll('.delete-book').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-id');
            if (confirm('Are you sure you want to remove this book from catalog?')) {
                const success = await apiRequest(`/api/books/${id}`, 'DELETE');
                if (success) {
                    showToast('Book removed successfully', 'success');
                    loadBooks();
                }
            }
        });
    });

    document.querySelectorAll('.checkout-book-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const bookId = btn.getAttribute('data-id');
            const data = await apiRequest('/api/borrow', 'POST', { book_id: bookId });
            if (data) {
                showToast('Book checked out successfully! Enjoy your read.', 'success');
                loadBooks();
            }
        });
    });

    document.querySelectorAll('.reserve-book-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const bookId = btn.getAttribute('data-id');
            const data = await apiRequest('/api/reserve', 'POST', { book_id: bookId });
            if (data) {
                showToast('Hold reservation successfully logged. We will notify you when returned.', 'success');
                loadBooks();
            }
        });
    });
}

// =========================================================================
// BORROW MODULE
// =========================================================================
function initBorrowListeners() {
    // Open New Record Modal (for librarians or quick user lookup checkouts)
    document.getElementById('btn-new-record').addEventListener('click', async () => {
        // Fetch fresh books and users to populate drop downs
        const booksData = await apiRequest('/api/books');

        let usersData = [];
        if (state.currentUser.role === 'librarian') {
            usersData = await apiRequest('/api/auth/users');
        }

        const bookSelect = document.getElementById('borrow-book-id');
        const userSelect = document.getElementById('borrow-user-id');

        bookSelect.innerHTML = '<option value="">-- Choose Book --</option>';
        userSelect.innerHTML = '<option value="">-- Choose Member --</option>';

        if (booksData) {
            booksData.filter(b => b.available_copies > 0).forEach(book => {
                bookSelect.innerHTML += `<option value="${book.id}">${book.title} (by ${book.author})</option>`;
            });
        }

        if (state.currentUser.role === 'librarian' && usersData) {
            usersData.filter(u => u.role === 'customer').forEach(user => {
                userSelect.innerHTML += `<option value="${user.id}">${user.full_name} (${user.username})</option>`;
            });
            userSelect.disabled = false;
        } else {
            // For customer, they can only checkout for themselves, so auto fill and disable selection
            userSelect.innerHTML += `<option value="${state.currentUser.id}" selected>${state.currentUser.full_name}</option>`;
            userSelect.disabled = true;
        }

        openModal('modal-borrow');
    });

    // Form submit for new borrow
    document.getElementById('borrow-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const book_id = document.getElementById('borrow-book-id').value;
        const user_id = document.getElementById('borrow-user-id').value;

        const body = { book_id, user_id };
        const data = await apiRequest('/api/borrow', 'POST', body);
        if (data) {
            closeModal('modal-borrow');
            showToast('Transaction logged successfully', 'success');
            loadBorrowRecords();
        }
    });
}

async function loadBorrowRecords() {
    const data = await apiRequest('/api/borrow/records');
    if (data) {
        state.borrowRecords = data;
        renderRecordsTable();
    }
}

function renderRecordsTable() {
    const tbody = document.getElementById('records-table-body');
    const emptyState = document.getElementById('records-empty-state');

    tbody.innerHTML = '';

    if (state.borrowRecords.length === 0) {
        emptyState.style.display = 'block';
        return;
    }
    emptyState.style.display = 'none';

    state.borrowRecords.forEach(rec => {
        const tr = document.createElement('tr');

        const isReturned = rec.status === 'returned';
        const isOverdue = !isReturned && (new Date(rec.due_date) < new Date());

        let statusClass = 'warning';
        let statusText = 'Borrowed';
        if (isReturned) {
            statusClass = 'success';
            statusText = 'Returned';
        } else if (isOverdue) {
            statusClass = 'danger';
            statusText = 'Overdue';
        }

        let actionButtons = '';
        if (!isReturned) {
            actionButtons += `
                <button class="action-link-btn return mark-returned-btn" data-id="${rec.id}">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg>
                    Mark Returned
                </button>
            `;
            if (rec.fine_amount > 0 && !rec.fine_paid) {
                actionButtons += `
                    <button class="action-link-btn warning pay-fine-btn" data-id="${rec.id}">
                        ₹ Pay Fine (₹${rec.fine_amount})
                    </button>
                `;
            }
        }

        // Librarians can delete record histories
        if (state.currentUser && state.currentUser.role === 'librarian') {
            actionButtons += `
                <button class="action-link-btn delete delete-record-btn" data-id="${rec.id}" title="Delete Record">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
                    Delete
                </button>
            `;
        }

        const returnDateVal = rec.return_date ? rec.return_date : '—';

        tr.innerHTML = `
            <td class="book-title-cell">${rec.book.title}</td>
            <td>${rec.user.full_name}</td>
            <td>${rec.borrow_date}</td>
            <td>${returnDateVal}</td>
            <td><span class="status-pill ${statusClass}">${statusText}</span></td>
            <td class="align-right">${actionButtons}</td>
        `;

        tbody.appendChild(tr);
    });

    // Bind event handlers
    document.querySelectorAll('.mark-returned-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-id');
            const data = await apiRequest(`/api/borrow/${id}/return`, 'POST');
            if (data) {
                showToast('Book returned successfully.', 'success');
                loadBorrowRecords();
            }
        });
    });

    document.querySelectorAll('.pay-fine-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-id');
            const data = await apiRequest(`/api/borrow/${id}/pay-fine`, 'POST');
            if (data) {
                showToast('Late return fine cleared successfully', 'success');
                loadBorrowRecords();
            }
        });
    });

    document.querySelectorAll('.delete-record-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-id');
            if (confirm('Permanently remove this transaction record from database?')) {
                const success = await apiRequest(`/api/borrow/records/${id}`, 'DELETE');
                if (success) {
                    showToast('Record deleted.', 'success');
                    loadBorrowRecords();
                }
            }
        });
    });
}

// REPORTS MODULE (Librarian dashboard)
async function loadReportsData() {
    const summary = await apiRequest('/api/reports/summary');
    const users = await apiRequest('/api/auth/users');

    if (summary) {
        document.getElementById('stat-total-books').textContent = summary.total_books;
        document.getElementById('stat-borrowed-books').textContent = summary.borrowed_books;
        document.getElementById('stat-overdue-books').textContent = summary.overdue_books;
        document.getElementById('stat-total-users').textContent = summary.total_users;
        document.getElementById('stat-unpaid-fines').textContent = `₹${parseFloat(summary.unpaid_fines).toFixed(2)}`;
        document.getElementById('stat-total-fines').textContent = `₹${parseFloat(summary.total_fines).toFixed(2)}`;
    }

    if (users) {
        state.users = users;
        renderUsersListTable();
    }
}

function renderUsersListTable() {
    const tbody = document.getElementById('users-table-body');
    tbody.innerHTML = '';

    state.users.forEach(u => {
        // Librarians cannot verify/unverify themselves in this UI
        const isSelf = u.id === state.currentUser.id;

        let actionBtn = '';
        if (!isSelf) {
            const toggleVal = !u.verified;
            const btnText = u.verified ? 'Suspend' : 'Verify & Activate';
            const btnClass = u.verified ? 'danger-btn' : 'primary-btn';

            actionBtn = `
                <button class="${btnClass} toggle-verify-user-btn" data-id="${u.id}" data-verify="${toggleVal}">
                    ${btnText}
                </button>
            `;
        } else {
            actionBtn = `<span class="text-muted">Current Session</span>`;
        }

        const tr = document.createElement('tr');
        const statusClass = u.verified ? 'success' : 'danger';
        const statusText = u.verified ? 'Active / Verified' : 'Suspended';

        tr.innerHTML = `
            <td><strong>${u.full_name}</strong></td>
            <td>${u.username}</td>
            <td>${u.email}</td>
            <td>${u.phone || '—'}</td>
            <td><span class="status-pill">${u.role}</span></td>
            <td><span class="status-pill ${statusClass}">${statusText}</span></td>
            <td class="align-right">${actionBtn}</td>
        `;

        tbody.appendChild(tr);
    });

    // Event listener
    document.querySelectorAll('.toggle-verify-user-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-id');
            const verify = btn.getAttribute('data-verify') === 'true';

            const data = await apiRequest(`/api/auth/users/${id}/verify?verified=${verify}`, 'POST');
            if (data) {
                showToast('Member status changed successfully', 'success');
                loadReportsData();
            }
        });
    });
}

// =========================================================================
// NOTIFICATION POLLER / DISPLAY
// =========================================================================
let notifPollInterval = null;

function startNotificationPoll() {
    fetchNotifications();
    // Poll notifications every 30 seconds
    notifPollInterval = setInterval(fetchNotifications, 30000);
}

function stopNotificationPoll() {
    if (notifPollInterval) {
        clearInterval(notifPollInterval);
        notifPollInterval = null;
    }
}

async function fetchNotifications() {
    if (!state.currentUser) return;
    const data = await apiRequest('/api/notifications?only_unread=true');
    if (data) {
        state.notifications = data;
        updateNotificationBadge();
    }
}

function updateNotificationBadge() {
    const badge = document.getElementById('notif-badge');
    const count = state.notifications.length;

    badge.textContent = count;
    if (count > 0) {
        badge.style.display = 'flex';
        // Add a gentle ringing bounce class for attention
        document.getElementById('notif-bell').classList.add('animate-ring');
    } else {
        badge.style.display = 'none';
    }
}

// Open Notifications Modal
document.getElementById('notif-bell').addEventListener('click', async () => {
    // Fetch all notifications (both read and unread) to show panel
    const allNotifs = await apiRequest('/api/notifications?only_unread=false');
    const listContainer = document.getElementById('notif-panel-list');

    listContainer.innerHTML = '';

    if (!allNotifs || allNotifs.length === 0) {
        listContainer.innerHTML = '<div class="empty-state"><p>No alerts or warnings recorded.</p></div>';
    } else {
        allNotifs.forEach(notif => {
            const div = document.createElement('div');
            div.className = 'notification-item';

            let markBtnHtml = '';
            if (!notif.is_read) {
                markBtnHtml = `
                    <button class="primary-btn mark-notif-read-btn" data-id="${notif.id}">
                        Clear Alert
                    </button>
                `;
            } else {
                markBtnHtml = `<span class="status-pill success">Checked</span>`;
            }

            const dt = new Date(notif.created_at).toLocaleString();

            div.innerHTML = `
                <div class="notification-content">
                    <p>${notif.content}</p>
                    <span class="notification-date">${dt}</span>
                </div>
                <div>${markBtnHtml}</div>
            `;
            listContainer.appendChild(div);
        });

        // Add action bindings
        document.querySelectorAll('.mark-notif-read-btn').forEach(btn => {
            btn.addEventListener('click', async () => {
                const id = btn.getAttribute('data-id');
                const data = await apiRequest(`/api/notifications/${id}/read`, 'POST');
                if (data) {
                    showToast('Notification cleared.', 'success');
                    fetchNotifications();
                    // trigger refresh of modal listing
                    document.getElementById('notif-bell').click();
                }
            });
        });
    }

    openModal('modal-notifications');
});

// =========================================================================
// MODALS MANAGEMENT HELPERS
// =========================================================================
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
    }
}

function initModalClosers() {
    // Close button clicking (X)
    document.querySelectorAll('.modal-close-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const modal = btn.closest('.modal-overlay');
            if (modal) closeModal(modal.id);
        });
    });

    // Cancel buttons inside modals
    document.querySelectorAll('.btn-close-modal').forEach(btn => {
        btn.addEventListener('click', () => {
            const modal = btn.closest('.modal-overlay');
            if (modal) closeModal(modal.id);
        });
    });

    // Clicking outside modal body closing
    document.querySelectorAll('.modal-overlay').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal(modal.id);
            }
        });
    });
}

// =========================================================================
// TOAST NOTIFICATIONS FEEDBACK
// =========================================================================
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    let iconSvg = '';
    if (type === 'success') {
        iconSvg = `<svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg>`;
    } else if (type === 'error') {
        iconSvg = `<svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>`;
    } else {
        iconSvg = `<svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>`;
    }

    toast.innerHTML = `
        ${iconSvg}
        <span>${message}</span>
    `;

    container.appendChild(toast);

    // Fade out after 4 seconds
    setTimeout(() => {
        toast.style.transition = 'opacity 0.5s ease';
        toast.style.opacity = '0';
        setTimeout(() => {
            if (toast.parentNode === container) {
                container.removeChild(toast);
            }
        }, 500);
    }, 4000);
}

// =========================================================================
// MEMBER MANAGEMENT (Librarian: Add New Member)
// =========================================================================
function initMemberListeners() {
    const btn = document.getElementById('btn-add-member');
    if (!btn) return;

    // Open the modal when button is clicked
    btn.addEventListener('click', () => {
        document.getElementById('add-member-form').reset();
        openModal('modal-add-member');
    });

    // Handle form submission to POST /api/auth/register
    document.getElementById('add-member-form').addEventListener('submit', async (e) => {
        e.preventDefault();

        const full_name = document.getElementById('member-fullname').value.trim();
        const phone = document.getElementById('member-phone').value.trim();
        const username = document.getElementById('member-username').value.trim();
        const email = document.getElementById('member-email').value.trim();
        const password = document.getElementById('member-password').value;
        const role = document.getElementById('member-role').value;

        const body = { email, username, password, full_name, phone, role };

        const data = await apiRequest('/api/auth/register', 'POST', body);
        if (data) {
            closeModal('modal-add-member');
            document.getElementById('add-member-form').reset();
            showToast(`Member "${data.full_name}" created successfully!`, 'success');
            // Refresh the users list in the Reports panel
            loadReportsData();
        }
    });
}

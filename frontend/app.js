// Ocean Across - Vanilla JavaScript Frontend
// No dependencies. Pure HTML, CSS, and JavaScript.

const API_URL = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
    ? 'http://localhost:8000/api'
    : `${window.location.origin}/api`;

// State management
const app = {
    user: null,
    currentPage: 'dashboard',
    events: [],
    enrollments: [],

    getAuthHeaders(includeJson = false) {
        const headers = { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` };
        if (includeJson) headers['Content-Type'] = 'application/json';
        return headers;
    },

    async fetchPaginated(url) {
        const response = await fetch(url, { headers: this.getAuthHeaders() });
        if (!response.ok) return [];
        const data = await response.json();
        return Array.isArray(data) ? data : (data.results || []);
    },

    getEventsUrl() {
        return this.user.role === 'Facilitator'
            ? `${API_URL}/events/my/`
            : `${API_URL}/events/`;
    },

    // Initialize app
    init() {
        this.checkAuth();
        this.setupEventListeners();
    },
    
    // Check if user is authenticated
    checkAuth() {
        const token = localStorage.getItem('access_token');
        if (token) {
            this.verifyToken();
        } else {
            this.showLoginPage();
        }
    },
    
    // Verify token with backend
    async verifyToken() {
        try {
            const token = localStorage.getItem('access_token');
            const response = await fetch(`${API_URL}/users/me/`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            
            if (response.ok) {
                this.user = await response.json();
                this.showMainApp();
                this.showPage('dashboard');
            } else {
                this.showLoginPage();
            }
        } catch (error) {
            console.error('Auth error:', error);
            this.showLoginPage();
        }
    },
    
    // Setup global event listeners
    setupEventListeners() {
        document.addEventListener('click', (e) => {
            if (e.target.id === 'logout-btn') {
                this.logout();
            }
            if (e.target.id === 'dashboard-nav') {
                this.showPage('dashboard');
            }
            if (e.target.id === 'events-nav') {
                this.showPage('events');
            }
            const enrollBtn = e.target.closest('.enroll-btn');
            if (enrollBtn && !enrollBtn.disabled) {
                this.enrollEvent(enrollBtn.dataset.eventId);
            }
            if (e.target.id === 'create-event-btn') {
                this.toggleEventForm();
            }
        });
        
        document.addEventListener('submit', (e) => {
            if (e.target.id === 'login-form') {
                e.preventDefault();
                this.login();
            }
            if (e.target.id === 'event-form') {
                e.preventDefault();
                this.createEvent();
            }
        });
    },
    
    // LOGIN PAGE
    showLoginPage() {
        const app = document.getElementById('app');
        app.innerHTML = `
            <div class="login-container">
                <div class="login-card">
                    <div class="login-header">
                        <h1>🌊 Ocean Across</h1>
                        <p>Events & Learning Platform</p>
                    </div>
                    
                    <form id="login-form" class="login-form">
                        <div class="form-group">
                            <label>Email</label>
                            <input type="email" id="email" placeholder="seeker1@oceanacross.com" value="seeker1@oceanacross.com" required>
                        </div>
                        
                        <div class="form-group">
                            <label>Password</label>
                            <input type="password" id="password" placeholder="SeekPass123" value="SeekPass123" required>
                        </div>
                        
                        <button type="submit" class="btn btn-primary">Login</button>
                        
                        <div id="error-message" class="error-message" style="display:none;"></div>
                    </form>
                    
                    <div class="demo-accounts">
                        <h3>📋 Demo Accounts</h3>
                        <div class="account-card">
                            <strong>Seeker</strong>
                            <p>seeker1@oceanacross.com</p>
                            <p>SeekPass123</p>
                        </div>
                        <div class="account-card">
                            <strong>Facilitator</strong>
                            <p>facilitator1@oceanacross.com</p>
                            <p>FacilPass123</p>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },
    
    // LOGIN HANDLER
    async login() {
        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;
        const errorDiv = document.getElementById('error-message');
        
        try {
            // Step 1: Get tokens
            const loginResponse = await fetch(`${API_URL}/auth/login/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            
            if (!loginResponse.ok) {
                throw new Error('Invalid email or password');
            }
            
            const { access_token } = await loginResponse.json();
            localStorage.setItem('access_token', access_token);
            
            // Step 2: Get user info
            const userResponse = await fetch(`${API_URL}/users/me/`, {
                headers: { 'Authorization': `Bearer ${access_token}` }
            });
            
            if (!userResponse.ok) throw new Error('Failed to get user info');
            
            this.user = await userResponse.json();
            this.showMainApp();
            this.showPage('dashboard');
            
        } catch (error) {
            errorDiv.textContent = error.message;
            errorDiv.style.display = 'block';
        }
    },
    
    // MAIN APP LAYOUT
    showMainApp() {
        const app = document.getElementById('app');
        const role = this.user.role || 'Unknown';
        
        app.innerHTML = `
            <nav class="navbar">
                <div class="navbar-container">
                    <div class="logo">🌊 Ocean Across</div>
                    <div class="nav-buttons">
                        <button id="dashboard-nav" class="nav-btn active">Dashboard</button>
                        <button id="events-nav" class="nav-btn">Events</button>
                    </div>
                    <div class="user-info">
                        <span class="role-badge">${role}</span>
                        <span class="user-email">${this.user.email}</span>
                        <button id="logout-btn" class="btn btn-secondary">Logout</button>
                    </div>
                </div>
            </nav>
            <main id="content" class="content"></main>
        `;
    },
    
    // SHOW PAGE
    showPage(page) {
        this.currentPage = page;
        
        // Update nav buttons
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        if (page === 'dashboard') {
            document.getElementById('dashboard-nav').classList.add('active');
            this.showDashboard();
        } else if (page === 'events') {
            document.getElementById('events-nav').classList.add('active');
            this.showEvents();
        }
    },
    
    // DASHBOARD PAGE
    async showDashboard() {
        const role = this.user.role;
        const content = document.getElementById('content');

        try {
            this.events = await this.fetchPaginated(this.getEventsUrl());
            if (role === 'Seeker') {
                this.enrollments = await this.fetchPaginated(`${API_URL}/enrollments/upcoming/`);
            }
        } catch (error) {
            console.error('Error fetching dashboard data:', error);
            this.events = [];
            this.enrollments = [];
        }

        let stats = {};
        let quickStartMsg = '';
        const now = new Date();

        if (role === 'Seeker') {
            stats = {
                label1: 'Available Events',
                value1: this.events.length,
                label2: 'Upcoming Events',
                value2: this.events.filter(e => new Date(e.starts_at) > now).length,
                label3: 'My Enrollments',
                value3: this.enrollments.length
            };
            quickStartMsg = 'Head to the <strong>Events</strong> page to browse available events and enroll!';
        } else if (role === 'Facilitator') {
            const totalEnrollments = this.events.reduce(
                (sum, e) => sum + (e.total_enrollments || 0),
                0
            );

            stats = {
                label1: 'Events Created',
                value1: this.events.length,
                label2: 'Upcoming Events',
                value2: this.events.filter(e => new Date(e.starts_at) > now).length,
                label3: 'Total Enrollments',
                value3: totalEnrollments
            };
            quickStartMsg = 'Go to the <strong>Events</strong> page to create new events and manage enrollments!';
        }
        
        content.innerHTML = `
            <div class="container">
                <h1>📊 Dashboard</h1>
                <p class="welcome">Welcome, <strong>${this.user.email}</strong> | Role: <strong>${role}</strong></p>
                
                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="stat-number">${stats.value1 || 0}</div>
                        <div class="stat-label">${stats.label1}</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-number">${stats.value2 || 0}</div>
                        <div class="stat-label">${stats.label2}</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-number">${stats.value3 || 0}</div>
                        <div class="stat-label">${stats.label3}</div>
                    </div>
                </div>
                
                <div class="quick-start">
                    <h3>🚀 Quick Start</h3>
                    <p>👉 ${quickStartMsg}</p>
                    <div style="margin-top: 1rem; font-size: 0.9rem; color: #666;">
                        ${role === 'Seeker' 
                            ? `<p>✅ Try enrolling in events to see them appear in your enrollments count!</p>` 
                            : `<p>✅ Create a new event from the Events page to increase your "Events Created" count!</p>`}
                    </div>
                </div>
            </div>
        `;
    },
    
    // EVENTS PAGE
    async showEvents() {
        const role = this.user.role;
        const content = document.getElementById('content');

        try {
            this.events = await this.fetchPaginated(this.getEventsUrl());
        } catch (error) {
            console.error('Error fetching events:', error);
            this.events = [];
        }
        
        let eventsHTML = '<div class="container">';
        
        if (role === 'Facilitator') {
            eventsHTML += `
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px;">
                    <h1>📅 My Events</h1>
                    <button id="create-event-btn" class="btn btn-success">+ Create Event</button>
                </div>
                
                <div id="event-form-container" style="display:none; margin-bottom: 2rem;">
                    <div class="event-form-wrapper">
                        <form id="event-form" class="event-form">
                            <h3>Create New Event</h3>
                            <div class="form-row">
                                <div class="form-group">
                                    <label>Event Title</label>
                                    <input type="text" id="event-title" placeholder="e.g., Python Workshop" required>
                                </div>
                                <div class="form-group">
                                    <label>Language</label>
                                    <input type="text" id="event-language" placeholder="e.g., English" required>
                                </div>
                            </div>
                            
                            <div class="form-group">
                                <label>Description</label>
                                <textarea id="event-description" placeholder="Event description..." required></textarea>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label>Location</label>
                                    <input type="text" id="event-location" placeholder="e.g., Online" required>
                                </div>
                                <div class="form-group">
                                    <label>Capacity</label>
                                    <input type="number" id="event-capacity" placeholder="30" required>
                                </div>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label>Start Date & Time</label>
                                    <input type="datetime-local" id="event-starts-at" required>
                                </div>
                                <div class="form-group">
                                    <label>End Date & Time</label>
                                    <input type="datetime-local" id="event-ends-at" required>
                                </div>
                            </div>
                            
                            <div class="form-actions">
                                <button type="submit" id="submit-event-btn" class="btn btn-success">Create Event</button>
                                <button type="button" class="btn btn-secondary" onclick="document.getElementById('event-form-container').style.display='none'">Cancel</button>
                            </div>
                        </form>
                    </div>
                </div>
            `;
        } else {
            eventsHTML += '<h1>🎯 Browse Events</h1>';
        }
        
        eventsHTML += '<div class="events-grid">';
        
        if (this.events.length === 0) {
            eventsHTML += '<p class="no-events">No events available</p>';
        } else {
            this.events.forEach(event => {
                const startDate = new Date(event.starts_at);
                const enrollmentCount = event.total_enrollments || 0;
                const capacity = event.capacity ?? 'Unlimited';
                const isFull = event.available_seats === 0;
                
                eventsHTML += `
                    <div class="event-card">
                        <div class="event-title">${event.title}</div>
                        <div class="event-description">${event.description || 'No description'}</div>
                        
                        <div class="event-metadata">
                            <div class="meta-item">📍 Location: ${event.location || 'TBD'}</div>
                            <div class="meta-item">🗣️ Language: ${event.language || 'English'}</div>
                            <div class="meta-item">👥 Enrolled: ${enrollmentCount}/${capacity}</div>
                            <div class="meta-item">⏰ ${startDate.toLocaleDateString()} ${startDate.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</div>
                        </div>
                        
                        <div class="event-footer">
                            <div class="facilitator">By: ${event.created_by_email || 'Unknown Facilitator'}</div>
                            <div class="event-actions">
                                ${role === 'Seeker' 
                                    ? `<button class="enroll-btn btn ${isFull ? 'btn-disabled' : 'btn-success'}" data-event-id="${event.id}" ${isFull ? 'disabled' : ''}>
                                        ${isFull ? '❌ Full' : '✅ Enroll'}
                                    </button>`
                                    : `<span class="badge badge-info">View</span>`
                                }
                            </div>
                        </div>
                    </div>
                `;
            });
        }
        
        eventsHTML += '</div></div>';
        content.innerHTML = eventsHTML;
    },
    
    // TOGGLE EVENT FORM
    toggleEventForm() {
        const formContainer = document.getElementById('event-form-container');
        formContainer.style.display = formContainer.style.display === 'none' ? 'block' : 'none';
    },
    
    // CREATE EVENT
    async createEvent() {
        const title = document.getElementById('event-title').value;
        const description = document.getElementById('event-description').value;
        const language = document.getElementById('event-language').value;
        const location = document.getElementById('event-location').value;
        const capacity = parseInt(document.getElementById('event-capacity').value);
        const starts_at = document.getElementById('event-starts-at').value;
        const ends_at = document.getElementById('event-ends-at').value;
        
        try {
            const response = await fetch(`${API_URL}/events/my/`, {
                method: 'POST',
                headers: this.getAuthHeaders(true),
                body: JSON.stringify({
                    title, description, language, location, capacity,
                    starts_at: new Date(starts_at).toISOString(),
                    ends_at: new Date(ends_at).toISOString()
                })
            });

            if (response.ok) {
                alert('✅ Event created successfully!');
                document.getElementById('event-form-container').style.display = 'none';
                this.showEvents();
            } else {
                const error = await response.json().catch(() => ({}));
                const message = error.detail
                    || Object.values(error).flat().join(', ')
                    || 'Failed to create event';
                alert('❌ ' + message);
            }
        } catch (error) {
            alert('Error: ' + error.message);
        }
    },
    
    // ENROLL IN EVENT
    async enrollEvent(eventId) {
        try {
            const response = await fetch(`${API_URL}/enrollments/${eventId}/enroll/`, {
                method: 'POST',
                headers: this.getAuthHeaders(true)
            });
            
            if (response.ok) {
                alert('✅ Successfully enrolled in event!');
                this.showEvents();
            } else {
                const error = await response.json();
                alert('❌ Error: ' + (error.detail || 'Failed to enroll'));
            }
        } catch (error) {
            alert('Error: ' + error.message);
        }
    },
    
    // LOGOUT
    logout() {
        localStorage.removeItem('access_token');
        this.user = null;
        this.showLoginPage();
    }
};

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => app.init());

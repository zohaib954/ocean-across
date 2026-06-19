# 🌊 Ocean Across Frontend - Vanilla JavaScript

**Zero dependencies. Pure HTML, CSS, and JavaScript.**

## Why Vanilla JS?

✅ **Lightning Fast** - No build process, no compilation  
✅ **Minimal Resources** - Just plain files, ~21KB total  
✅ **No node_modules** - No massive folder to deploy  
✅ **Perfect for Servers** - No framework overhead  
✅ **Instant Loading** - Works immediately  

## Quick Start

```bash
cd frontend
python server.py
```

Then open: **http://localhost:3000**

## Files

```
frontend/
├── index.html          # Main HTML
├── app.js              # All logic (~400 lines)
├── styles.css          # Professional styling
├── server.py           # Python server
└── README.md           # This file
```

## Features

✨ **Login** - Email/password with JWT tokens  
📊 **Dashboard** - Role-specific statistics  
🎯 **Events Browser** - Browse and filter events  
✏️ **Event Creator** - Create events (Facilitators)  
👥 **Role-Based UI** - Different views for each role  
📱 **Responsive** - Works on all devices  

## Test Accounts

**Seeker:**
- Email: seeker1@oceanacross.com
- Password: SeekPass123

**Facilitator:**
- Email: facilitator1@oceanacross.com
- Password: FacilPass123

## How It Works

1. **Login** - Enter email/password, get JWT token
2. **Dashboard** - See role-specific stats
3. **Events** - Browse all events
4. **Actions** - Enroll (Seeker) or Create (Facilitator)

## API Integration

Connects to Django backend:
```
http://localhost:8000/api/
```

Endpoints:
- `POST /auth/login/` - Get JWT token
- `GET /users/me/` - Get current user
- `GET /events/` - List events
- `POST /events/` - Create event
- `POST /enrollments/` - Enroll in event

## Performance

| Metric | Value |
|--------|-------|
| Total Size | ~21KB |
| Load Time | < 500ms |
| Dependencies | 0 |
| Build Time | 0s |

## Browser Support

- Chrome/Edge: ✅
- Firefox: ✅
- Safari: ✅
- Mobile: ✅

## Development

### Edit Styles
Just modify `styles.css` - no build needed!

### Add Features
1. Add method to `app` object in `app.js`
2. Add UI elements to page method
3. Refresh browser - instant update

### Deploy
Copy `index.html`, `app.js`, `styles.css` to any web server

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Blank page | Check F12 console for errors |
| Can't login | Ensure Django backend is running |
| API errors | Check CORS in Django settings |
| Port 3000 in use | `python server.py -p 3001` |

---

**No build process. No npm. No bloat. Just vanilla JavaScript.** 🚀

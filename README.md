# BDC Dynamic Web Application

A modern web application for BDC data management and export functionality.

## 🚀 Quick Start

After pulling from the repository, simply run one of these commands:

### Windows
```bash
python setup.py
# Then double-click: run_backend.bat
# For frontend: double-click run_frontend.bat
```

### Linux/Mac
```bash
python3 setup.py
# Then run: ./run_backend.sh
# For frontend: ./run_frontend.sh
```

## 📋 Prerequisites

- Python 3.8 or higher
- Access to BDC database (VPN required outside office)
- Database credentials (provided separately)

## 🔧 Manual Setup (if needed)

1. **Navigate to backend directory**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment**
   ```bash
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Set up environment file**
   ```bash
   # Copy config.env to .env (if config.env exists)
   cp config.env .env
   ```

6. **Run the application**
   ```bash
   python start.py
   ```

## 🌐 Access Points

Once running, the application will be available at:

- **Frontend**: http://localhost:5173
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/healthz

## 📁 Project Structure

```
BDC Dynamic Web App/
├── backend/                 # FastAPI backend
│   ├── app/                # Application code
│   ├── requirements.txt    # Python dependencies
│   ├── start.py           # Startup script
│   └── README.md          # Backend documentation
├── config.env             # Environment configuration
├── setup.py              # Auto-setup script
├── run_backend.bat       # Windows run script
├── run_backend.sh        # Unix run script
└── README.md            # This file
```

## 🔒 Security

- Database access is read-only
- Credentials are encrypted and stored in environment variables
- IP-based access control (office network/VPN required)

## 🛠️ Development

- **Backend**: FastAPI with PostgreSQL
- **Frontend**: React + Material UI + Vite
- **Database**: PostgreSQL 15+ with optimized connection pooling

## 📞 Support

For issues or questions, contact the DB team.

---

**Note**: This project uses Git for version control. Follow standard Git workflow for code reviews and deployments.

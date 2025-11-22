# MongoDB Setup Guide

Since Docker isn't available, here are the easiest ways to get MongoDB running:

## Option 1: MongoDB Atlas (Cloud - Recommended) ⭐

**No installation required!** This is the fastest way to get started.

### Steps:

1. **Create Free Account**
   - Go to https://www.mongodb.com/cloud/atlas/register
   - Sign up with email or Google/GitHub

2. **Create Free Cluster**
   - Click "Build a Database"
   - Choose **M0 (Free)** tier
   - Select a cloud provider and region (closest to you)
   - Click "Create"

3. **Set Up Database Access**
   - Go to "Database Access" in left sidebar
   - Click "Add New Database User"
   - Choose "Password" authentication
   - Create username and password (save these!)
   - Set privileges to "Atlas admin" or "Read and write to any database"
   - Click "Add User"

4. **Configure Network Access**
   - Go to "Network Access" in left sidebar
   - Click "Add IP Address"
   - Click "Allow Access from Anywhere" (for development) or add your IP
   - Click "Confirm"

5. **Get Connection String**
   - Go to "Database" → "Connect"
   - Choose "Connect your application"
   - Copy the connection string (looks like: `mongodb+srv://username:password@cluster.mongodb.net/...`)
   - Replace `<password>` with your actual password
   - Replace `<username>` with your actual username

6. **Use in Application**
   - Add to `.env` file:
     ```
     MONGODB_URI=mongodb+srv://yourusername:yourpassword@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
     MONGODB_DB_NAME=room_service_agent
     ```
   - Or paste directly in Streamlit sidebar when running the app
   - **Note**: If your password contains special characters (`@`, `:`, `/`, `#`, etc.), the app will automatically URL-encode them. If you encounter encoding errors, you can manually encode special characters or use a password without them.

**That's it!** The app will automatically seed the menu data on first connection.

---

## Option 2: Install MongoDB on Windows

If you prefer local MongoDB:

1. **Download MongoDB Community Server**
   - Visit: https://www.mongodb.com/try/download/community
   - Select: Windows, MSI package
   - Download and run installer

2. **Installation Options**
   - Choose "Complete" installation
   - Check "Install MongoDB as a Service"
   - Check "Install MongoDB Compass" (optional GUI tool)

3. **Verify Installation**
   - MongoDB should start automatically as a Windows service
   - Check Services (Win+R → `services.msc`) for "MongoDB"

4. **Use in Application**
   - Default connection: `mongodb://localhost:27017`
   - Add to `.env`:
     ```
     MONGODB_URI=mongodb://localhost:27017
     MONGODB_DB_NAME=room_service_agent
     ```

---

## Option 3: Install Docker Desktop (If You Want Docker)

1. **Download Docker Desktop**
   - Visit: https://www.docker.com/products/docker-desktop/
   - Download Docker Desktop for Windows
   - Install and restart your computer

2. **Start Docker Desktop**
   - Launch Docker Desktop from Start menu
   - Wait for it to fully start (whale icon in system tray)

3. **Run MongoDB Container**
   ```powershell
   docker run -d -p 27017:27017 --name mongodb mongo:6
   ```

4. **Verify Container is Running**
   ```powershell
   docker ps
   ```
   You should see the mongodb container listed.

---

## Quick Test

After setting up any option, test the connection:

```python
from pymongo import MongoClient

# Replace with your connection string
uri = "mongodb://localhost:27017"  # or your Atlas URI
client = MongoClient(uri)
db = client.test_database
print("Connected successfully!")
client.close()
```

---

## Troubleshooting

### Atlas Connection Issues
- **"IP not whitelisted"**: Add your IP in Network Access settings
- **"Authentication failed"**: Double-check username/password in connection string
- **"Timeout"**: Check your internet connection and firewall
- **"Username and password must be escaped"**: This happens when your password has special characters. The app should auto-fix this, but if it persists:
  - The app automatically URL-encodes credentials, but you can test with `python test_mongodb.py`
  - Alternatively, regenerate your MongoDB password without special characters
  - Or manually URL-encode: `@` → `%40`, `:` → `%3A`, `/` → `%2F`, `#` → `%23`

### Local MongoDB Issues
- **"Connection refused"**: MongoDB service isn't running. Start it from Services panel
- **Port 27017 in use**: Another application is using the port. Change MongoDB port or stop the other app

### General
- Check the Streamlit app sidebar for connection error messages
- First run automatically seeds menu data - wait a few seconds
- If menu doesn't appear, check MongoDB Compass or Atlas UI to verify data was inserted


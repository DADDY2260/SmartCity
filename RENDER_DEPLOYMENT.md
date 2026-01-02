# 🚀 Deploying SmartCity Project on Render

This guide will help you deploy your SmartCity infrastructure monitoring system on Render.

## 📋 Prerequisites

1. **GitHub Account** - Your code should be pushed to GitHub
2. **Render Account** - Sign up at [render.com](https://render.com)
3. **API Keys** - You'll need:
   - OpenWeather API Key (optional but recommended)
   - Google Maps API Key (optional)
   - NASA API Key (optional)

## 🎯 Quick Deployment (Using render.yaml)

### Step 1: Push render.yaml to GitHub

The `render.yaml` file is already configured. Make sure it's committed and pushed:

```bash
git add render.yaml
git commit -m "Add Render deployment configuration"
git push origin master
```

### Step 2: Deploy on Render

1. **Go to Render Dashboard**: https://dashboard.render.com
2. **Click "New +"** → **"Blueprint"**
3. **Connect your GitHub repository**: `DADDY2260/SmartCity`
4. **Render will detect `render.yaml`** and create services automatically
5. **Configure Environment Variables**:
   - Go to each service → Environment tab
   - Add your API keys:
     - `OPENWEATHER_API_KEY` (get from https://openweathermap.org/api)
     - `GOOGLE_MAPS_API_KEY` (get from https://console.cloud.google.com)
     - `NASA_API_KEY` (get from https://api.nasa.gov)

### Step 3: Wait for Deployment

- Render will automatically:
  - Install dependencies from `requirements.txt`
  - Build your application
  - Start the web service
  - Your app will be available at: `https://smartcity-web.onrender.com`

## 🔧 Manual Deployment (Alternative Method)

If you prefer manual setup:

### Step 1: Create Web Service

1. Go to **Render Dashboard** → **New +** → **Web Service**
2. **Connect GitHub** and select `DADDY2260/SmartCity`
3. **Configure**:
   - **Name**: `smartcity-web`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `cd enhanced_interface && uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Plan**: Choose Starter (free) or Standard/Pro (paid)

### Step 2: Add Environment Variables

In the **Environment** tab, add:

```env
PYTHON_VERSION=3.11.0
OPENWEATHER_API_KEY=your_openweather_key_here
GOOGLE_MAPS_API_KEY=your_google_maps_key_here
NASA_API_KEY=your_nasa_key_here
```

### Step 3: Optional - Add Redis Service

1. **New +** → **Redis**
2. **Name**: `smartcity-redis`
3. **Plan**: Starter (free tier available)
4. **Add Redis URL to Web Service**:
   - In web service → Environment
   - Add: `REDIS_URL` = (copy from Redis service connection string)

## 🔍 Health Check

Your app includes a health check endpoint at `/health`. Render will automatically monitor this.

## 📊 Monitoring

- **Logs**: View real-time logs in Render Dashboard
- **Metrics**: Monitor CPU, Memory, and Request metrics
- **Alerts**: Set up email alerts for service issues

## 🔄 Auto-Deploy

Render automatically deploys when you push to your GitHub repository's main/master branch.

## ⚙️ Configuration Details

### Port Configuration

The app automatically uses Render's `$PORT` environment variable. The code has been updated to:
- Read `PORT` from environment (Render sets this automatically)
- Default to port 8000 for local development

### Static Files

Static files are served from the `enhanced_interface/static/` directory.

### WebSocket Support

WebSocket connections are supported at `/ws` endpoint.

## 🐛 Troubleshooting

### Build Fails

1. **Check logs** in Render Dashboard
2. **Verify requirements.txt** is correct
3. **Check Python version** (should be 3.8+)

### App Crashes on Startup

1. **Check environment variables** are set correctly
2. **Review logs** for import errors
3. **Verify all dependencies** are in requirements.txt

### API Keys Not Working

1. **Verify keys** are set in Environment tab
2. **Check API key permissions** in respective dashboards
3. **Review API rate limits**

### Redis Connection Issues

- Redis is optional - the app works without it
- If you add Redis, ensure `REDIS_URL` is set correctly
- Check Redis service is running in Render Dashboard

## 📝 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `PORT` | Auto-set | Port number (set by Render) |
| `OPENWEATHER_API_KEY` | Optional | OpenWeather API key for weather data |
| `GOOGLE_MAPS_API_KEY` | Optional | Google Maps API key for geocoding |
| `NASA_API_KEY` | Optional | NASA API key for satellite data |
| `REDIS_URL` | Optional | Redis connection string (if using Redis) |

## 🚀 Post-Deployment

After deployment:

1. **Test the health endpoint**: `https://your-app.onrender.com/health`
2. **Check API docs**: `https://your-app.onrender.com/docs`
3. **Test dashboard**: `https://your-app.onrender.com/`
4. **Monitor logs** for any errors

## 💡 Tips

- **Free tier**: Render free tier spins down after 15 minutes of inactivity
- **Upgrade**: For production, consider Standard or Pro plans
- **Custom domain**: Add your domain in Render Dashboard → Settings
- **SSL**: Automatically provided by Render

## 📚 Additional Resources

- [Render Documentation](https://render.com/docs)
- [FastAPI Deployment Guide](https://fastapi.tiangolo.com/deployment/)
- [Project README](../README.md)

---

**Need Help?** Check the logs in Render Dashboard or review the [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for more details.


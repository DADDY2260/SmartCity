# ⚡ Quick Deploy to Render - 5 Minutes

## 🚀 Fastest Way to Deploy

1. **Push to GitHub** (if not already done):
   ```bash
   git add render.yaml enhanced_interface/main.py live_system.py real_time_monitor.py
   git commit -m "Add Render deployment configuration"
   git push origin master
   ```

2. **Go to Render Dashboard**: https://dashboard.render.com

3. **Click "New +"** → **"Blueprint"**

4. **Connect GitHub** → Select `DADDY2260/SmartCity`

5. **Render auto-detects `render.yaml`** → Click "Apply"

6. **Add Environment Variables** (in each service):
   - `OPENWEATHER_API_KEY` = (your key)
   - `GOOGLE_MAPS_API_KEY` = (your key)  
   - `NASA_API_KEY` = (your key)

7. **Wait 5-10 minutes** for deployment

8. **Your app is live!** 🎉

## 📍 Your App URL

After deployment, your app will be at:
```
https://smartcity-web.onrender.com
```

## ✅ Test It

- Health Check: `https://smartcity-web.onrender.com/health`
- Dashboard: `https://smartcity-web.onrender.com/`
- API Docs: `https://smartcity-web.onrender.com/docs`

## 🔑 Get API Keys (Optional)

- **OpenWeather**: https://openweathermap.org/api (Free tier available)
- **Google Maps**: https://console.cloud.google.com (Free tier available)
- **NASA**: https://api.nasa.gov (Free, no key needed but recommended)

## ⚠️ Important Notes

- **Free tier** spins down after 15 min inactivity (first request may be slow)
- **Upgrade to paid** for always-on service
- **Redis is optional** - app works without it

## 🆘 Need Help?

See [RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md) for detailed guide.


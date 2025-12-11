# API Keys Guide for CNM Project

## ✅ **Already Configured**
- **OPENWEATHER_API_KEY** - Working! ✅ (Weather data)

---

## 🔥 **HIGH PRIORITY** (Currently Used in Code)

These APIs are actively referenced in your codebase and will enhance functionality:

### 1. **GOOGLE_MAPS_API_KEY** ⭐⭐⭐
- **Why**: Used for geocoding, location services, and map displays
- **Where used**: `satellite_data_collector.py`, `city_simulator.py`, location extraction
- **Get it**: https://console.cloud.google.com/google/maps-apis
- **Free tier**: $200/month credit (plenty for development)
- **Setup**: Enable "Maps JavaScript API" and "Geocoding API"

### 2. **NASA_API_KEY** ⭐⭐⭐
- **Why**: Satellite imagery and earth observation data
- **Where used**: `satellite_data_collector.py`, satellite data collection
- **Get it**: https://api.nasa.gov/ (completely FREE)
- **Setup**: Just sign up and get instant API key

---

## 📊 **MEDIUM PRIORITY** (Enhance Social Media & Data Collection)

### 3. **TWITTER_API_KEY + TWITTER_API_SECRET + TWITTER_ACCESS_TOKEN + TWITTER_ACCESS_TOKEN_SECRET** ⭐⭐
- **Why**: Social media sentiment analysis, citizen complaints collection
- **Where used**: `social_media_collector.py`, sentiment analysis
- **Get it**: https://developer.twitter.com/en/portal/dashboard
- **Free tier**: Basic tier available (limited requests)
- **Alternative**: Use free tier or web scraping

### 4. **REDDIT_CLIENT_ID + REDDIT_CLIENT_SECRET** ⭐⭐
- **Why**: Social media monitoring, citizen feedback collection
- **Where used**: `social_media_collector.py`
- **Get it**: https://www.reddit.com/prefs/apps (completely FREE)
- **Setup**: Create app → get client_id and secret

---

## 🌟 **LOW PRIORITY** (Optional Features)

### 5. **DATA_GOV_API_KEY** (India Government Data) ⭐
- **Why**: Official Mumbai infrastructure data
- **Get it**: https://data.gov.in/ (Indian government data portal)
- **Note**: May require registration

### 6. **FACEBOOK_APP_ID + FACEBOOK_APP_SECRET** ⭐
- **Why**: Social media monitoring
- **Get it**: https://developers.facebook.com/
- **Note**: Mostly optional, can use web scraping instead

---

## 🆓 **FREE ALTERNATIVES** (No API Keys Needed)

Your project already has fallbacks, but these free services work without API keys:

1. **OpenStreetMap** - No key needed for basic map features
2. **USGS Earth Explorer** - Free satellite data (account registration only)
3. **ESA Copernicus Hub** - Free satellite imagery
4. **Public APIs** - Many government portals have free access

---

## 📋 **Recommended Priority Order**

### **Week 1-2: Essential APIs**
1. ✅ **OPENWEATHER_API_KEY** - Already done!
2. **NASA_API_KEY** - Easy, free, instant
3. **GOOGLE_MAPS_API_KEY** - $200 free credit monthly

### **Week 3-4: Social Media APIs**
4. **REDDIT_CLIENT_ID + REDDIT_CLIENT_SECRET** - Free, easy setup
5. **TWITTER_API_KEY** (full set) - For social sentiment analysis

### **Optional: When Needed**
6. **DATA_GOV_API_KEY** - For official Mumbai data
7. Other social media APIs - Only if needed

---

## 🚀 **Quick Setup Guide**

### **NASA API (5 minutes)**
```bash
# 1. Go to: https://api.nasa.gov/
# 2. Click "Generate API Key"
# 3. Fill form (name, email)
# 4. Copy key instantly
# 5. Add to .env: NASA_API_KEY=your_key_here
```

### **Google Maps API (10 minutes)**
```bash
# 1. Go to: https://console.cloud.google.com/
# 2. Create project (or use existing)
# 3. Enable APIs: "Maps JavaScript API" + "Geocoding API"
# 4. Create credentials → API Key
# 5. Add to .env: GOOGLE_MAPS_API_KEY=your_key_here
# 6. Optional: Restrict key to your domain for security
```

### **Reddit API (5 minutes)**
```bash
# 1. Go to: https://www.reddit.com/prefs/apps
# 2. Click "create another app..."
# 3. Name: "CNM Infrastructure Monitor"
# 4. Type: "script"
# 5. Redirect URI: http://localhost:8000
# 6. Copy "client_id" (under the app name) and "secret"
# 7. Add to .env:
#    REDDIT_CLIENT_ID=your_client_id
#    REDDIT_CLIENT_SECRET=your_secret
```

---

## 💡 **Pro Tips**

1. **Start with free APIs**: NASA and Reddit are completely free
2. **Google Maps**: $200/month free credit covers ~40,000 requests (more than enough for dev)
3. **Twitter**: Basic tier works for development, upgrade later if needed
4. **Security**: Never commit `.env` file to git (already in `.gitignore` ✅)
5. **Testing**: Your system has fallbacks, so missing keys won't break it

---

## ✅ **Current Status**

- ✅ **OPENWEATHER_API_KEY** - Configured and working
- ⏳ **NASA_API_KEY** - Recommended next (free, easy)
- ⏳ **GOOGLE_MAPS_API_KEY** - Recommended for maps/geocoding
- ⏳ **REDDIT_API** - Recommended for social monitoring
- ⏳ **TWITTER_API** - Optional but useful

---

## 🔐 **Security Note**

All API keys should be in your `.env` file (which is gitignored). Never commit API keys to version control!


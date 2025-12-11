# Google Maps API Setup Guide

## ✅ API Key Status

Your Google Maps API key is configured: `AIzaSyBJEfUh4BFf5_kT6a_YUrdMgSkSFfPlgNQ`

However, the **Geocoding API** needs to be enabled in your Google Cloud Console for backend geocoding to work.

---

## 🔧 Required APIs to Enable

To fully utilize Google Maps in your CNM project, you need to enable these APIs:

### **1. Maps JavaScript API** ⭐ (Currently Active)
- **Used for**: Interactive maps in the dashboard
- **Status**: ✅ Should be working (used in dashboard)

### **2. Geocoding API** ⚠️ (Needs to be Enabled)
- **Used for**: Converting addresses to coordinates (backend)
- **Current Status**: ❌ Not enabled
- **Error**: "This API project is not authorized to use this API"

### **3. Places API** (Optional but Recommended)
- **Used for**: Location search and place details
- **Status**: Not configured

---

## 📋 Step-by-Step Setup Instructions

### **Step 1: Access Google Cloud Console**

1. Go to: https://console.cloud.google.com/
2. Select your project (or create a new one)
3. Navigate to **APIs & Services** → **Library**

### **Step 2: Enable Required APIs**

#### **Enable Geocoding API:**
1. Search for **"Geocoding API"**
2. Click on it
3. Click **"Enable"** button
4. Wait a few seconds for activation

#### **Enable Places API (Optional):**
1. Search for **"Places API"**
2. Click **"Enable"**
3. This enables location search features

### **Step 3: Verify API Key Restrictions (Optional but Recommended)**

1. Go to **APIs & Services** → **Credentials**
2. Click on your API key: `AIzaSyBJEfUh4BFf5_kT6a_YUrdMgSkSFfPlgNQ`
3. Under **"API restrictions"**, select **"Restrict key"**
4. Choose these APIs:
   - ✅ Maps JavaScript API
   - ✅ Geocoding API
   - ✅ Places API (if enabled)
5. Under **"Application restrictions"**, add your domain/localhost for security
6. Click **"Save"**

### **Step 4: Test the APIs**

After enabling, test with:

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run the test script
python test_google_maps.py
```

You should see ✅ marks instead of ❌ errors.

---

## 💰 Billing Information

### **Free Tier:**
- **$200 USD credit per month** from Google
- Covers approximately:
  - 28,000 map loads
  - 40,000 geocoding requests
  - 17,000 place searches

### **Pricing (After Free Credit):**
- **Maps JavaScript API**: $0.007 per load
- **Geocoding API**: $0.005 per request
- **Places API**: $0.017 per search

For development, the free tier is usually sufficient.

---

## 🔍 Troubleshooting

### **Issue: "API project not authorized"**
- **Solution**: Enable the Geocoding API in Google Cloud Console (see Step 2)

### **Issue: "This API key is not authorized"**
- **Solution**: Check API restrictions on your key (Step 3)
- Make sure the required APIs are selected

### **Issue: "RefererNotAllowedMapError"**
- **Solution**: Add your domain/localhost to Application restrictions
- Or remove restrictions for development

### **Issue: Dashboard map not loading**
- **Solution**: 
  1. Check browser console for errors
  2. Verify Maps JavaScript API is enabled
  3. Check if API key is correct in HTML

---

## 📊 Current Integration Status

| Component | Status | Notes |
|-----------|--------|-------|
| Dashboard Map | ✅ Working | Uses Maps JavaScript API |
| Backend Geocoding | ❌ Needs Setup | Enable Geocoding API |
| Location Search | ⚠️ Optional | Enable Places API for full features |

---

## ✅ Quick Checklist

- [ ] Enable **Geocoding API** in Google Cloud Console
- [ ] (Optional) Enable **Places API**
- [ ] (Optional) Set API key restrictions for security
- [ ] Test with `python test_google_maps.py`
- [ ] Verify dashboard map loads correctly

---

## 🎯 Next Steps

After enabling the APIs:

1. **Restart your server** (if running)
2. **Run the test script** to verify geocoding works
3. **Check the dashboard** - the map should load with Google Maps
4. **Test geocoding** in your application

---

## 📚 Useful Links

- [Google Cloud Console](https://console.cloud.google.com/)
- [Google Maps Platform Documentation](https://developers.google.com/maps/documentation)
- [Geocoding API Guide](https://developers.google.com/maps/documentation/geocoding)
- [Pricing Calculator](https://mapsplatform.google.com/pricing/)

---

**Note**: It may take a few minutes for API changes to propagate after enabling them.


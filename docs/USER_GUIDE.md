# 📖 CNM System User Guide

## Overview

The Mumbai AI Infrastructure Management Platform is a comprehensive real-time monitoring system that uses AI to detect infrastructure problems and generate solutions for Mumbai's urban infrastructure.

---

## 🚀 Quick Start

### Starting the System

1. **Activate Virtual Environment**
   ```bash
   # Windows
   .\venv\Scripts\Activate.ps1
   
   # Linux/Mac
   source venv/bin/activate
   ```

2. **Start the Server**
   ```bash
   cd enhanced_interface
   python main.py
   ```

3. **Access the Dashboard**
   - Open your browser to: `http://localhost:8000`
   - The dashboard will automatically load with live data

---

## 🎯 Dashboard Features

### Main Dashboard Overview Tab

The overview tab provides a comprehensive view of the system:

- **System Status**: Real-time system health and operational status
- **Mumbai Map**: Interactive Google Maps showing infrastructure monitoring
- **Recent Problems**: AI-detected infrastructure issues
- **Active Solutions**: AI-generated solutions for infrastructure problems
- **Live Weather Data**: Real-time Mumbai weather conditions
- **System Alerts**: Critical infrastructure alerts

### Problems Tab

View all detected infrastructure problems:

- **Problem List**: All current infrastructure issues
- **Severity Indicators**: Color-coded priority levels (High/Medium/Low)
- **Location Mapping**: Problems shown on Mumbai map
- **AI Confidence Scores**: Reliability indicators for each detection

### Solutions Tab

View AI-generated solutions:

- **Solution Details**: Comprehensive solution information
- **Implementation Plans**: Step-by-step action plans
- **Cost Estimates**: Economic feasibility analysis
- **Status Tracking**: Progress monitoring

### Quality & Analytics Tab

Advanced analytics and quality metrics:

- **Performance Metrics**: System performance indicators
- **Data Quality**: Data collection and processing quality
- **Trend Analysis**: Historical patterns and predictions
- **Efficiency Reports**: Solution effectiveness metrics

---

## 🗺️ Using the Mumbai Map

### Map Features

- **District Markers**: Color-coded markers for different Mumbai districts
  - 🔴 Red: Commercial areas
  - 🟢 Green: Residential areas
  - 🟠 Orange: Planned developments

- **Problem Markers**: Red markers showing infrastructure problems
- **Solution Markers**: Green markers showing implemented solutions

### Interacting with the Map

1. **Click any marker** to see detailed information
2. **Zoom in/out** using mouse wheel or controls
3. **Pan** by clicking and dragging
4. **Switch map layers** using map controls

---

## 📊 Understanding the Data

### Problem Detection

The AI system automatically detects problems from:

- **Social Media Posts**: Citizen complaints and reports
- **Satellite Imagery**: Infrastructure damage identification
- **Sensor Data**: Real-time infrastructure monitoring
- **Visual Data**: Image-based damage detection

### Solution Generation

AI-generated solutions include:

- **Problem Analysis**: Detailed problem assessment
- **Solution Strategy**: Recommended approach
- **Implementation Plan**: Step-by-step execution guide
- **Cost-Benefit Analysis**: Economic feasibility
- **Resource Requirements**: Materials and personnel needed
- **Timeline Estimates**: Expected completion time

---

## 🔔 Alerts and Notifications

### Alert Types

- **Critical Alerts**: Immediate attention required (red)
- **Warning Alerts**: Important issues needing monitoring (orange)
- **Information Alerts**: Status updates and information (blue)

### Alert Actions

- **Acknowledge All**: Mark all alerts as reviewed
- **View Details**: Click alert for more information
- **Filter Alerts**: Use severity filters to focus on priority items

---

## ⚙️ System Status

### Status Indicators

- **Operational**: System running normally (green)
- **Warning**: Minor issues detected (yellow)
- **Critical**: System problems requiring attention (red)

### Performance Metrics

Monitor real-time system performance:

- **Response Time**: API response latency
- **Data Processing**: Data collection and analysis speed
- **AI Accuracy**: Problem detection accuracy rates
- **System Uptime**: Availability statistics

---

## 🌐 WebSocket Connection

The dashboard uses WebSocket for real-time updates:

- **Automatic Reconnection**: System automatically reconnects if connection drops
- **Live Data**: Real-time updates without page refresh
- **Connection Status**: Visual indicator shows connection state

---

## 🔍 Troubleshooting

### Dashboard Not Loading

1. Check if server is running: `python main.py`
2. Verify port 8000 is not in use
3. Check browser console for errors (F12)
4. Clear browser cache (Ctrl+F5)

### Map Not Displaying

1. Verify Google Maps API key is configured in `.env`
2. Check API key restrictions allow `localhost:8000`
3. Enable Maps JavaScript API in Google Cloud Console
4. See `GOOGLE_MAPS_SETUP_GUIDE.md` for details

### No Data Showing

1. Verify live system is running
2. Check API endpoints: `http://localhost:8000/api/v1/status`
3. Review server logs for errors
4. Ensure data collection is active

---

## 📱 Mobile Access

The dashboard is optimized for mobile devices:

- **Responsive Design**: Automatically adapts to screen size
- **Touch-Friendly**: Easy interaction on touchscreens
- **Mobile Menu**: Optimized navigation for small screens

---

## 🆘 Getting Help

### Resources

- **API Documentation**: `http://localhost:8000/docs`
- **Technical Docs**: See `docs/` directory
- **Setup Guides**: Check root directory README files

### Support

For issues or questions:
1. Check troubleshooting section above
2. Review server logs for error messages
3. Consult technical documentation
4. Contact development team

---

## 📝 Tips for Best Experience

1. **Use Modern Browser**: Chrome, Firefox, or Edge (latest versions)
2. **Enable JavaScript**: Required for full functionality
3. **Stable Internet**: For real-time updates and map loading
4. **Hard Refresh**: Use Ctrl+F5 if page seems outdated
5. **Check Console**: F12 developer tools for debugging

---

**Last Updated**: November 2025
**Version**: 3.0.0


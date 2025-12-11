# 🔌 CNM System API Reference

## Base URL

```
http://localhost:8000
```

---

## 📋 API Endpoints

### System Status

#### `GET /api/v1/status`

Get current system status and health information.

**Response**:
```json
{
  "status": "operational",
  "uptime": 3600,
  "version": "3.0.0",
  "components": {
    "monitor": "active",
    "detector": "active",
    "simulator": "active"
  }
}
```

---

### Infrastructure Data

#### `GET /api/v1/infrastructure`

Get real-time infrastructure monitoring data including weather, traffic, and system metrics.

**Response**:
```json
{
  "timestamp": "2025-11-04T00:00:00Z",
  "mumbai_weather": {
    "temperature": 26,
    "condition": "Partly cloudy",
    "humidity": 75,
    "wind_speed": 12,
    "rainfall": 0.5,
    "visibility": 8,
    "monsoon_alert": false
  },
  "traffic": {
    "status": "moderate",
    "congestion_level": 0.6
  },
  "infrastructure_health": {
    "overall_score": 0.85,
    "roadways": 0.82,
    "water_systems": 0.88,
    "power_grid": 0.90
  }
}
```

---

### Problems

#### `GET /api/v1/problems`

Get all detected infrastructure problems.

**Query Parameters**:
- `severity` (optional): Filter by severity (`high`, `medium`, `low`)
- `location` (optional): Filter by location
- `limit` (optional): Limit number of results (default: 50)

**Response**:
```json
{
  "problems": [
    {
      "id": "PROB_001",
      "type": "Road Damage",
      "title": "Pothole detected on Marine Drive",
      "location": "Marine Drive, Mumbai",
      "severity": "high",
      "ai_confidence": 0.92,
      "detected_at": "2025-11-04T00:00:00Z",
      "description": "Large pothole detected in northbound lane",
      "coordinates": {
        "lat": 18.9444,
        "lng": 72.8256
      }
    }
  ],
  "total": 15,
  "timestamp": "2025-11-04T00:00:00Z"
}
```

---

### Solutions

#### `GET /api/v1/solutions`

Get all AI-generated solutions.

**Query Parameters**:
- `status` (optional): Filter by status (`generated`, `in_progress`, `completed`)
- `problem_id` (optional): Filter by problem ID
- `limit` (optional): Limit number of results (default: 50)

**Response**:
```json
{
  "solutions": [
    {
      "id": "SOL_001",
      "problem_id": "PROB_001",
      "type": "Road Repair",
      "title": "Pothole repair and resurfacing",
      "location": "Marine Drive, Mumbai",
      "status": "generated",
      "efficiency": "85%",
      "cost_estimate": 250000,
      "estimated_duration": "5 days",
      "implementation_plan": {
        "steps": [
          "Site inspection",
          "Traffic diversion",
          "Pothole filling",
          "Resurfacing",
          "Quality check"
        ]
      },
      "generated_at": "2025-11-04T00:00:00Z"
    }
  ],
  "total": 12,
  "timestamp": "2025-11-04T00:00:00Z"
}
```

---

### Alerts

#### `GET /api/v1/alerts`

Get all active system alerts.

**Query Parameters**:
- `severity` (optional): Filter by severity (`critical`, `warning`, `info`)
- `acknowledged` (optional): Filter acknowledged status (true/false)

**Response**:
```json
{
  "alerts": [
    {
      "id": "ALT_001",
      "type": "infrastructure",
      "severity": "critical",
      "message": "Critical infrastructure failure detected",
      "location": "Bandra Kurla Complex",
      "timestamp": "2025-11-04T00:00:00Z",
      "acknowledged": false,
      "ai_generated": true
    }
  ],
  "total": 5,
  "timestamp": "2025-11-04T00:00:00Z"
}
```

---

### Progress Tracking

#### `GET /api/v1/progress`

Get solution implementation progress.

**Response**:
```json
{
  "progress": [
    {
      "solution_id": "SOL_001",
      "problem_id": "PROB_001",
      "status": "in_progress",
      "completion_percentage": 60,
      "current_phase": "Resurfacing",
      "estimated_completion": "2025-11-09T00:00:00Z",
      "last_updated": "2025-11-04T00:00:00Z"
    }
  ],
  "total": 8,
  "timestamp": "2025-11-04T00:00:00Z"
}
```

---

## 🔌 WebSocket API

### Connection

Connect to WebSocket server:

```javascript
const ws = new WebSocket('ws://localhost:8765');
```

### Subscribe to Updates

```json
{
  "type": "subscribe"
}
```

### Message Types

#### System Status Update
```json
{
  "type": "system_status",
  "timestamp": "2025-11-04T00:00:00Z",
  "data": {
    "status": "operational",
    "uptime": 3600
  }
}
```

#### Problem Update
```json
{
  "type": "problems",
  "timestamp": "2025-11-04T00:00:00Z",
  "data": {
    "problems": [...]
  }
}
```

#### Solution Update
```json
{
  "type": "solutions",
  "timestamp": "2025-11-04T00:00:00Z",
  "data": {
    "solutions": [...]
  }
}
```

#### Alert Update
```json
{
  "type": "alerts",
  "timestamp": "2025-11-04T00:00:00Z",
  "data": {
    "alerts": [...]
  }
}
```

---

## 📝 Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad Request |
| 404 | Not Found |
| 500 | Internal Server Error |

---

## 🔐 Authentication

Currently, the API is open for development. Production deployment should include:
- API key authentication
- Rate limiting
- User authorization

---

## 📊 Rate Limits

- **API Requests**: 100 requests/minute per IP
- **WebSocket Connections**: 10 concurrent connections
- **Data Updates**: 30-second intervals

---

## 📚 Interactive API Documentation

Full interactive API documentation available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

**Last Updated**: November 2025
**API Version**: v1


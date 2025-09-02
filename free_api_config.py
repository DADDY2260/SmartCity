#!/usr/bin/env python3
"""
Free API Configuration for Student Projects

This configuration uses only free APIs and services to avoid costs
while maintaining full functionality for the data collection module.
"""

# 🆓 FREE API CONFIGURATION
FREE_API_CONFIG = {
    # 📱 Social Media - FREE Alternatives
    "social_media": {
        "twitter": {
            "use_free_api": True,
            "free_alternatives": [
                "tweepy (free developer account)",
                "web scraping with requests",
                "public RSS feeds"
            ],
            "rate_limits": "300 requests per 15 minutes (free tier)",
            "setup_cost": "$0"
        },
        "reddit": {
            "use_free_api": True,
            "free_alternatives": ["praw (completely free)"],
            "rate_limits": "1000 requests per hour",
            "setup_cost": "$0"
        },
        "instagram": {
            "use_free_api": False,
            "free_alternatives": [
                "web scraping (free)",
                "public hashtag monitoring",
                "citizen science apps"
            ],
            "rate_limits": "Unlimited (scraping)",
            "setup_cost": "$0"
        },
        "facebook": {
            "use_free_api": False,
            "free_alternatives": [
                "public page scraping",
                "community group monitoring",
                "citizen reports"
            ],
            "rate_limits": "Unlimited (scraping)",
            "setup_cost": "$0"
        }
    },
    
    # 🛰️ Satellite Data - FREE Sources
    "satellite": {
        "landsat": {
            "use_free_api": True,
            "free_alternatives": ["USGS Earth Explorer (completely free)"],
            "data_access": "Unlimited free downloads",
            "setup_cost": "$0"
        },
        "sentinel": {
            "use_free_api": True,
            "free_alternatives": ["ESA Copernicus Open Access Hub (free)"],
            "data_access": "Unlimited free downloads",
            "setup_cost": "$0"
        },
        "google_maps": {
            "use_free_api": False,
            "free_alternatives": [
                "OpenStreetMap (completely free)",
                "MapBox free tier (50,000 requests/month)",
                "CartoDB free tier"
            ],
            "rate_limits": "Unlimited (OpenStreetMap)",
            "setup_cost": "$0"
        }
    },
    
    # 🏛️ Government Data - FREE Sources
    "government": {
        "municipal_portals": {
            "use_free_api": True,
            "free_alternatives": [
                "Public government websites",
                "Open data portals",
                "Freedom of Information requests"
            ],
            "data_access": "Public information (free)",
            "setup_cost": "$0"
        },
        "traffic_data": {
            "use_free_api": True,
            "free_alternatives": [
                "Public traffic APIs",
                "OpenStreetMap traffic data",
                "Community-contributed data"
            ],
            "data_access": "Public data (free)",
            "setup_cost": "$0"
        }
    },
    
    # 📡 IoT Sensors - FREE Alternatives
    "sensors": {
        "traffic_sensors": {
            "use_free_api": True,
            "free_alternatives": [
                "Public traffic cameras",
                "Community sensor networks",
                "Open data initiatives"
            ],
            "data_access": "Public feeds (free)",
            "setup_cost": "$0"
        },
        "air_quality": {
            "use_free_api": True,
            "free_alternatives": [
                "EPA AirNow API (free)",
                "OpenAQ platform (free)",
                "Community monitoring stations"
            ],
            "data_access": "Public data (free)",
            "setup_cost": "$0"
        }
    }
}

# 🚀 IMPLEMENTATION GUIDE

def get_free_implementation_guide():
    """Get a guide for implementing free alternatives."""
    return {
        "social_media": {
            "twitter": {
                "steps": [
                    "1. Create free Twitter developer account",
                    "2. Install tweepy: pip install tweepy",
                    "3. Use free API keys (300 requests/15min)",
                    "4. Implement rate limiting and fallback to scraping"
                ],
                "code_example": """
# Free Twitter implementation
import tweepy
auth = tweepy.OAuthHandler(consumer_key, consumer_secret)
auth.set_access_token(access_token, access_token_secret)
api = tweepy.API(auth, wait_on_rate_limit=True)
                """
            },
            "reddit": {
                "steps": [
                    "1. Create Reddit app (free)",
                    "2. Install praw: pip install praw",
                    "3. Use free API access (1000 requests/hour)",
                    "4. Monitor infrastructure-related subreddits"
                ],
                "code_example": """
# Free Reddit implementation
import praw
reddit = praw.Reddit(
    client_id="your_client_id",
    client_secret="your_client_secret",
    user_agent="InfrastructureMonitor/1.0"
)
                """
            }
        },
        "satellite": {
            "landsat": {
                "steps": [
                    "1. Register for free USGS Earth Explorer account",
                    "2. Use landsatxplore library (free)",
                    "3. Download imagery via HTTP (free)",
                    "4. Process with open-source tools"
                ],
                "code_example": """
# Free Landsat implementation
from landsatxplore.api import API
api = API('your_username', 'your_password')
scenes = api.search(
    dataset='landsat_ot_c2_l2',
    bbox=(-122.5, 37.5, -122.0, 38.0),
    start_date='2023-01-01',
    end_date='2023-12-31'
)
                """
            },
            "openstreetmap": {
                "steps": [
                    "1. Use OSMnx library (free)",
                    "2. Access OpenStreetMap data (free)",
                    "3. No API keys required",
                    "4. Unlimited requests"
                ],
                "code_example": """
# Free OpenStreetMap implementation
import osmnx as ox
G = ox.graph_from_place('Mumbai, India', network_type='drive')
ox.plot_graph(G)
                """
            }
        }
    }

# 💰 COST COMPARISON

def get_cost_comparison():
    """Compare free vs paid API costs."""
    return {
        "free_implementation": {
            "total_cost": "$0",
            "monthly_cost": "$0",
            "setup_cost": "$0",
            "limitations": [
                "Rate limits on some free APIs",
                "Limited data access for some services",
                "May require web scraping for some data"
            ],
            "advantages": [
                "Completely free",
                "Suitable for student projects",
                "No credit card required",
                "Unlimited development time"
            ]
        },
        "paid_implementation": {
            "total_cost": "$500-2000/month",
            "monthly_cost": "$50-200",
            "setup_cost": "$100-500",
            "limitations": [
                "High costs for student budgets",
                "Credit card required",
                "Usage limits and overage charges"
            ],
            "advantages": [
                "Higher rate limits",
                "Better data quality",
                "Official support",
                "More reliable access"
            ]
        }
    }

# 🔧 FREE ALTERNATIVE IMPLEMENTATIONS

def get_free_alternatives():
    """Get specific free alternatives for each data source."""
    return {
        "visual_data": {
            "cctv_cameras": [
                "Public traffic cameras (free)",
                "Community-contributed feeds",
                "Open source camera networks"
            ],
            "drone_feeds": [
                "Public drone footage",
                "Community drone mapping projects",
                "Open source drone data"
            ]
        },
        "social_media": {
            "twitter": "tweepy + free developer account",
            "reddit": "praw (completely free)",
            "instagram": "web scraping + public hashtags",
            "facebook": "public page scraping",
            "linkedin": "public profile monitoring"
        },
        "satellite": {
            "landsat": "USGS Earth Explorer (free)",
            "sentinel": "ESA Copernicus Hub (free)",
            "maps": "OpenStreetMap + OSMnx (free)"
        },
        "government": {
            "portals": "Public website scraping",
            "apis": "Open data initiatives",
            "data": "Freedom of Information requests"
        },
        "sensors": {
            "traffic": "Public traffic APIs + community data",
            "air_quality": "EPA AirNow + OpenAQ (free)",
            "structural": "Community monitoring networks"
        }
    }

# 📚 RESOURCES FOR STUDENTS

def get_student_resources():
    """Get resources specifically for student projects."""
    return {
        "free_apis": [
            "https://github.com/public-apis/public-apis",
            "https://rapidapi.com/collection/free-apis",
            "https://apilist.fun/"
        ],
        "open_data": [
            "https://data.gov/",
            "https://opendata.esa.int/",
            "https://www.openstreetmap.org/"
        ],
        "tutorials": [
            "https://realpython.com/twitter-bot-python-tweepy/",
            "https://praw.readthedocs.io/en/stable/",
            "https://landsatxplore.readthedocs.io/"
        ],
        "communities": [
            "r/learnpython",
            "r/datascience",
            "r/gis",
            "Stack Overflow"
        ]
    }

if __name__ == "__main__":
    print("🆓 FREE API CONFIGURATION FOR STUDENT PROJECTS")
    print("=" * 60)
    
    guide = get_free_implementation_guide()
    alternatives = get_free_alternatives()
    resources = get_student_resources()
    
    print("\n✅ FREE ALTERNATIVES AVAILABLE:")
    for category, items in alternatives.items():
        print(f"\n{category.upper()}:")
        for item, alternative in items.items():
            print(f"  • {item}: {alternative}")
    
    print("\n💰 COST COMPARISON:")
    costs = get_cost_comparison()
    print(f"  • Free Implementation: {costs['free_implementation']['total_cost']}")
    print(f"  • Paid Implementation: {costs['paid_implementation']['total_cost']}")
    
    print("\n🚀 NEXT STEPS:")
    print("  1. Use the existing mock implementations (already working)")
    print("  2. Implement free API alternatives using the guide above")
    print("  3. Focus on data processing and analysis (the valuable part)")
    print("  4. Build a portfolio project that demonstrates your skills")
    
    print("\n💡 PRO TIP:")
    print("  Most successful projects focus on data ANALYSIS, not just collection.")
    print("  Use free data sources and focus on building intelligent algorithms!") 
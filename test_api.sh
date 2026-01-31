#!/bin/bash

# CalmRoute TfL API Test Script
# Usage: ./test_api.sh [base_url]
# Default base_url: http://localhost:8000

BASE_URL="${1:-http://localhost:8000}"

echo "🧪 Testing CalmRoute TfL API at $BASE_URL"
echo "=========================================="

# Test 1: Health Check
echo ""
echo "📋 Test 1: Health Check"
echo "------------------------"
curl -X GET "$BASE_URL/health" \
  -H "Content-Type: application/json" \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 2: Basic Route Request (Minimal)
echo ""
echo "📋 Test 2: Basic Route Request (No preferences, no time)"
echo "--------------------------------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Kings Cross Station",
    "destination": "Liverpool Street Station",
    "preferences": {},
    "travel_date": null,
    "start_time": null,
    "arrive_by": false
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 3: Route with User Preferences
echo ""
echo "📋 Test 3: Route with User Preferences"
echo "--------------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Victoria Station",
    "destination": "Camden Town",
    "preferences": {
      "avoid_crowds": true,
      "avoid_noise": true,
      "avoid_heat": false,
      "prefer_buses": false,
      "minimise_changes": true
    },
    "travel_date": null,
    "start_time": null,
    "arrive_by": false
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 4: Route with Specific Date and Time
echo ""
echo "📋 Test 4: Route with Specific Date and Departure Time"
echo "------------------------------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Paddington",
    "destination": "London Bridge",
    "preferences": {
      "avoid_crowds": true,
      "avoid_noise": false,
      "avoid_heat": false,
      "prefer_buses": false,
      "minimise_changes": false
    },
    "travel_date": "2026-02-01",
    "start_time": "09:00:00",
    "arrive_by": false
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 5: Route with Arrival Time
echo ""
echo "📋 Test 5: Route with Arrival Time (arrive_by: true)"
echo "----------------------------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Heathrow Terminal 5",
    "destination": "Waterloo Station",
    "preferences": {
      "avoid_crowds": false,
      "avoid_noise": false,
      "avoid_heat": false,
      "prefer_buses": false,
      "minimise_changes": true
    },
    "travel_date": "2026-02-01",
    "start_time": "18:00:00",
    "arrive_by": true
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 6: Route with Bus Preference
echo ""
echo "📋 Test 6: Route with Bus Preference"
echo "------------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Oxford Circus",
    "destination": "Piccadilly Circus",
    "preferences": {
      "avoid_crowds": false,
      "avoid_noise": false,
      "avoid_heat": false,
      "prefer_buses": true,
      "minimise_changes": false
    },
    "travel_date": null,
    "start_time": null,
    "arrive_by": false
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

# Test 7: All Preferences Enabled
echo ""
echo "📋 Test 7: All Preferences Enabled"
echo "----------------------------------"
curl -X POST "$BASE_URL/route" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Stratford",
    "destination": "Westminster",
    "preferences": {
      "avoid_crowds": true,
      "avoid_noise": true,
      "avoid_heat": true,
      "prefer_buses": true,
      "minimise_changes": true
    },
    "travel_date": "2026-02-03",
    "start_time": "08:30:00",
    "arrive_by": false
  }' \
  -w "\nStatus: %{http_code}\n" \
  -s | jq '.'

echo ""
echo "✅ All tests completed!"
echo ""
echo "Note: Make sure the API server is running with: python3 main.py"
echo "or: uvicorn main:app --reload"

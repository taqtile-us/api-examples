#!/usr/bin/python
# ============================================================
# Read a CSV file and output the measurement columns into manifest API
# Taqtile 2020
# Author: John Tomizuka
# ===============================================

import requests
import json
import datetime
import time
import os
import getpass

# Authentication
# ===============

# Get authentication details from user
print("Manifest API Authentication")
print("-" * 30)
auth_url = input("Enter auth URL (default: https://test.taqmanifest.com/rest/signin/v2): ").strip()
if not auth_url:
    auth_url = "https://test.taqmanifest.com/rest/signin/v2"

login = input("Enter your email: ").strip()
password = getpass.getpass("Enter your password: ")

auth_payload = "{\r\n  \"email\" : \"" + login + "\",\r\n  \"password\" : \"" + password + "\"\r\n}"

headers = {

    'Content-Type': "application/json",

    'Cache-Control': "no-cache"

    }

auth_response = requests.request("POST", auth_url, data=auth_payload, headers=headers)

# Uncomment to see response codes
print(auth_response.text)
print(json.dumps(auth_response.json(), sort_keys=True, indent=4))

json_data = json.loads(auth_response.text)
token = (json_data['user']['token'])

#print("token equals " + token)

# measurement_url = "https://[domain].taqmanifest.com/graphql/v2"
measurement_url = "https://test.taqmanifest.com/graphql/v2"

# Asset Search Functions
# ======================

def search_asset_by_serial(serial_number, token, url):
    """Search for asset by serial number (supports partial matching)"""
    query_payload = {
        "query": """
        query($serial: String!) {
            assets(where: {serialNumber: {contains: $serial, mode: insensitive}}) {
                id
                name
                serialNumber
                assetTagId
                location {
                    name
                }
            }
        }
        """,
        "variables": {
            "serial": serial_number
        }
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def search_asset_by_tag_id(tag_id, token, url):
    """Search for asset by asset tag ID (supports partial matching)"""
    query_payload = {
        "query": """
        query($tagId: String!) {
            assets(where: {assetTagId: {contains: $tagId, mode: insensitive}}) {
                id
                name
                serialNumber
                assetTagId
                location {
                    name
                }
            }
        }
        """,
        "variables": {
            "tagId": tag_id
        }
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def search_asset_class_by_description(description, token, url):
    """Search for asset classes by description (supports partial matching)"""
    # Try a simpler query first to see available fields
    query_payload = {
        "query": """
        query {
            assetClasses {
                id
                name
                description
            }
        }
        """
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def get_assets_for_asset_class(asset_class_id, token, url):
    """Get all assets that belong to a specific asset class"""
    query_payload = {
        "query": """
        query($assetClassId: Int!) {
            assets(where: {assetClassId: {equals: $assetClassId}}) {
                id
                name
                serialNumber
                assetTagId
                location {
                    name
                }
                assetClass {
                    id
                    name
                }
            }
        }
        """,
        "variables": {
            "assetClassId": int(asset_class_id)
        }
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def display_asset_classes(asset_classes):
    """Display found asset classes in a formatted way"""
    if not asset_classes:
        print("No asset classes found.")
        return None
    
    print("\nFound Asset Classes:")
    print("-" * 60)
    for i, asset_class in enumerate(asset_classes, 1):
        print(f"{i}. ID: {asset_class['id']}")
        print(f"   Name: {asset_class.get('name', 'N/A')}")
        print(f"   Description: {asset_class.get('description', 'N/A')}")
        print("-" * 60)
    
    return asset_classes

def display_assets(assets):
    """Display found assets in a formatted way"""
    if not assets:
        print("No assets found.")
        return None
    
    print("\nFound Assets:")
    print("-" * 60)
    for i, asset in enumerate(assets, 1):
        location = asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'
        asset_class_name = asset.get('assetClass', {}).get('name', 'N/A') if asset.get('assetClass') else 'N/A'
        print(f"{i}. ID: {asset['id']}")
        print(f"   Name: {asset.get('name', 'N/A')}")
        print(f"   Serial: {asset.get('serialNumber', 'N/A')}")
        print(f"   Tag ID: {asset.get('assetTagId', 'N/A')}")
        print(f"   Location: {location}")
        print(f"   Asset Class: {asset_class_name}")
        print("-" * 60)
    
    return assets

def get_meters_for_asset(asset_id, token, url):
    """Get all meters available for an asset based on its asset class"""
    # First try to get the asset to find its asset class ID
    query_payload = {
        "query": """
        query($assetId: Int!) {
            asset(id: $assetId) {
                id
                assetClass {
                    id
                }
            }
        }
        """,
        "variables": {
            "assetId": int(asset_id)
        }
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def get_meters_for_asset_class(asset_class_id, token, url):
    """Get meters from the meters table using asset class ID"""
    query_payload = {
        "query": """
        query($assetId: Int, $assetClassId: Int) {
            meters(assetClassId: $assetClassId, assetId: $assetId) {
                id
                name
                description
                unitName
                position
                rotation
                assetClassId
            }
        }
        """,
        "variables": {
            "assetClassId": int(asset_class_id)
        }
    }
    
    headers = {
        'Content-Type': "application/json",
        'Authorization': token,
        'Cache-Control': "no-cache"
    }
    
    response = requests.post(url, json=query_payload, headers=headers)
    return response.json()

def display_meters(meters):
    """Display available meters in a formatted way"""
    if not meters:
        print("No meters found for this asset class.")
        return None
    
    print("\nAvailable Meters:")
    print("-" * 70)
    for i, meter in enumerate(meters, 1):
        print(f"{i}. ID: {meter['id']}")
        print(f"   Name: {meter.get('name', 'N/A')}")
        print(f"   Unit: {meter.get('unitName', 'N/A')}")
        print(f"   Asset Class ID: {meter.get('assetClassId', 'N/A')}")
        if meter.get('description'):
            print(f"   Description: {meter['description']}")
        if meter.get('position'):
            print(f"   Position: {meter['position']}")
        print("-" * 70)
    
    return meters

# date = datetime.datetime.now
# assetID = "[asset ID]"
# meterID = "[meter ID]"
# measurement = "[value]"
# source = '[Manual or Sensor]'
# measurement_payload = "{\r\n  \"query\":\"mutation($data: MeasurementInput!){addMeasurement(data: $data)}\", \r\n \"variables\": {\n \"data\" : {\n  \"meterId\" : \""+ meterID + "\",\n \"assetId\" : \"" + assetID + "\",\n \"value\" : \"" + measurement + "\",\n \"source\" : \""+ source + "\" }\n }\n }"
# headers = {
#     'Content-Type': "application/json",
#     'Authorization': token,
#     'Cache-Control': "no-cache",
#     }
# measurement_response = requests.request("POST", measurement_url, data=measurement_payload, headers=headers)
# print(measurement_response.text)

# Asset Search and Selection
# ==========================

print("\nAsset Search")
print("-" * 15)
print("Search supports partial matching (case-insensitive)")
search_method = input("Search asset by (1) Serial Number, (2) Asset Tag ID, (3) Asset Class Description, or (4) Enter Asset ID directly? (1/2/3/4): ").strip()

assetID = None
selected_asset = None

if search_method == "1":
    # Search by serial number
    serial_number = input("Enter serial number (partial match supported): ").strip()
    if serial_number:
        print("Searching for asset...")
        result = search_asset_by_serial(serial_number, token, measurement_url)
        
        if 'data' in result and result['data']['assets']:
            assets = display_assets(result['data']['assets'])
            if len(assets) == 1:
                assetID = assets[0]['id']
                selected_asset = assets[0]
                print(f"Selected asset ID: {assetID}")
            else:
                choice = input(f"Enter choice (1-{len(assets)}): ").strip()
                try:
                    idx = int(choice) - 1
                    if 0 <= idx < len(assets):
                        assetID = assets[idx]['id']
                        selected_asset = assets[idx]
                        print(f"Selected asset ID: {assetID}")
                    else:
                        print("Invalid choice.")
                except ValueError:
                    print("Invalid input.")
        else:
            print("No assets found matching that serial number.")
            
elif search_method == "2":
    # Search by asset tag ID
    tag_id = input("Enter asset tag ID (partial match supported): ").strip()
    if tag_id:
        print("Searching for asset...")
        result = search_asset_by_tag_id(tag_id, token, measurement_url)
        
        if 'data' in result and result['data']['assets']:
            assets = display_assets(result['data']['assets'])
            if len(assets) == 1:
                assetID = assets[0]['id']
                selected_asset = assets[0]
                print(f"Selected asset ID: {assetID}")
            else:
                choice = input(f"Enter choice (1-{len(assets)}): ").strip()
                try:
                    idx = int(choice) - 1
                    if 0 <= idx < len(assets):
                        assetID = assets[idx]['id']
                        selected_asset = assets[idx]
                        print(f"Selected asset ID: {assetID}")
                    else:
                        print("Invalid choice.")
                except ValueError:
                    print("Invalid input.")
        else:
            print("No assets found matching that asset tag ID.")
            
elif search_method == "3":
    # Search by asset class description
    class_description = input("Enter asset class description (partial match supported): ").strip()
    if class_description:
        print("Searching for asset classes...")
        result = search_asset_class_by_description(class_description, token, measurement_url)
        
        # Debug: Print the asset class search response
        print("DEBUG - Asset Class Search Response:")
        print(json.dumps(result, indent=2))
        
        if 'data' in result and result['data']['assetClasses']:
            # Filter asset classes client-side since server-side filtering isn't supported
            all_asset_classes = result['data']['assetClasses']
            filtered_asset_classes = []
            
            for asset_class in all_asset_classes:
                description = asset_class.get('description', '').lower()
                name = asset_class.get('name', '').lower()
                if (class_description.lower() in description or 
                    class_description.lower() in name):
                    filtered_asset_classes.append(asset_class)
            
            if filtered_asset_classes:
                asset_classes = display_asset_classes(filtered_asset_classes)
                
                # Let user choose asset class
                if len(asset_classes) == 1:
                    selected_asset_class = asset_classes[0]
                    print(f"Selected asset class: {selected_asset_class.get('name', 'N/A')} (ID: {selected_asset_class['id']})")
                else:
                    choice = input(f"Select asset class (1-{len(asset_classes)}): ").strip()
                    try:
                        idx = int(choice) - 1
                        if 0 <= idx < len(asset_classes):
                            selected_asset_class = asset_classes[idx]
                            print(f"Selected asset class: {selected_asset_class.get('name', 'N/A')} (ID: {selected_asset_class['id']})")
                        else:
                            print("Invalid choice.")
                            selected_asset_class = None
                    except ValueError:
                        print("Invalid input.")
                        selected_asset_class = None
            else:
                print(f"No asset classes found matching '{class_description}'")
                selected_asset_class = None
            
            # Now get all assets for the selected asset class
            if selected_asset_class:
                print(f"\nFetching all assets for asset class '{selected_asset_class.get('name', 'N/A')}'...")
                assets_result = get_assets_for_asset_class(selected_asset_class['id'], token, measurement_url)
                
                # Debug: Print the assets-for-asset-class response
                print("DEBUG - Assets for Asset Class Response:")
                print(json.dumps(assets_result, indent=2))
                
                if 'data' in assets_result and assets_result['data']['assets']:
                    assets = display_assets(assets_result['data']['assets'])
                    
                    if len(assets) == 1:
                        assetID = assets[0]['id']
                        selected_asset = assets[0]
                        print(f"Selected asset ID: {assetID}")
                    else:
                        choice = input(f"Select asset (1-{len(assets)}): ").strip()
                        try:
                            idx = int(choice) - 1
                            if 0 <= idx < len(assets):
                                assetID = assets[idx]['id']
                                selected_asset = assets[idx]
                                print(f"Selected asset ID: {assetID}")
                            else:
                                print("Invalid choice.")
                        except ValueError:
                            print("Invalid input.")
                else:
                    print("No assets found for this asset class.")
        else:
            print("No asset classes found matching that description.")

# Fallback to manual entry if search didn't work or user chose option 4
if not assetID:
    assetID = input("Enter Asset ID directly: ").strip()

# Get measurement data from user
# ===============================

print("\nMeasurement Data Entry")
print("-" * 25)
if selected_asset:
    print(f"Selected Asset: {selected_asset.get('name', 'N/A')} (ID: {assetID})")

# Get available meters for the asset
meterID = None
selected_meter = None

if assetID:
    print("\nFetching asset class information...")
    asset_result = get_meters_for_asset(assetID, token, measurement_url)
    
    # Debug: Print the asset response
    print("DEBUG - Asset API Response:")
    print(json.dumps(asset_result, indent=2))
    
    if ('data' in asset_result and 
        asset_result['data']['asset'] and 
        asset_result['data']['asset']['assetClass']):
        
        asset_class_id = asset_result['data']['asset']['assetClass']['id']
        print(f"Found asset class ID: {asset_class_id}")
        
        print("Fetching meters for asset class...")
        meters_result = get_meters_for_asset_class(asset_class_id, token, measurement_url)
        
        # Debug: Print the meters response
        print("DEBUG - Meters API Response:")
        print(json.dumps(meters_result, indent=2))
        
        if ('data' in meters_result and 
            meters_result['data']['meters']):
            
            print(f"Asset Class ID: {asset_class_id}")
            
            meters = display_meters(meters_result['data']['meters'])
            
            if len(meters) == 1:
                # Auto-select if only one meter
                meterID = meters[0]['id']
                selected_meter = meters[0]
                print(f"Auto-selected meter: {selected_meter.get('name', 'N/A')} (ID: {meterID})")
            else:
                # Let user choose from multiple meters
                choice = input(f"Select meter (1-{len(meters)}) or press Enter to enter Meter ID manually: ").strip()
                if choice:
                    try:
                        idx = int(choice) - 1
                        if 0 <= idx < len(meters):
                            meterID = meters[idx]['id']
                            selected_meter = meters[idx]
                            print(f"Selected meter: {selected_meter.get('name', 'N/A')} (ID: {meterID})")
                        else:
                            print("Invalid choice.")
                    except ValueError:
                        print("Invalid input.")
        else:
            print("No meter templates found for this asset class.")
            if 'errors' in meters_result:
                print("DEBUG - Meters API Errors:", meters_result['errors'])
    else:
        print("Could not find asset class for this asset.")
        if 'errors' in asset_result:
            print("DEBUG - Asset API Errors:", asset_result['errors'])

# Fallback to manual meter ID entry
if not meterID:
    meterID = input("Enter Meter ID: ").strip()
# Get measurement value with unit context
if selected_meter and selected_meter.get('unitName'):
    unit = selected_meter['unitName']
    measurement = input(f"Enter measurement value (in {unit}): ").strip()
else:
    measurement = input("Enter measurement value: ").strip()

source = input("Enter source (Manual/Sensor, default: Manual): ").strip()
if not source:
    source = 'Manual'

# Validate and convert inputs
try:
    meter_id_int = int(meterID)
    asset_id_int = int(assetID)
    
    # Try to convert measurement to float for validation
    try:
        measurement_float = float(measurement)
    except ValueError:
        print(f"Error: Measurement value '{measurement}' is not a valid number.")
        exit(1)
    
except ValueError as e:
    print(f"Error: Invalid ID format - {e}")
    exit(1)

date = datetime.datetime.now

# Create proper JSON payload structure
measurement_payload = {
    "query": "mutation($data: MeasurementInput!){addMeasurement(data: $data)}",
    "variables": {
        "data": {
            "meterId": meter_id_int,
            "assetId": asset_id_int,
            "value": str(measurement),  # Value might need to be string
            "source": source
        }
    }
}

headers = {
    'Content-Type': "application/json",
    'Authorization': token,
    'Cache-Control': "no-cache",
}

# Send request with proper JSON payload
measurement_response = requests.post(measurement_url, json=measurement_payload, headers=headers)

# Handle API response and errors
try:
    response_data = measurement_response.json()
    
    if 'errors' in response_data:
        print("API Errors:")
        for error in response_data['errors']:
            print(f"- {error['message']}")
        
        # Check for common validation errors and provide helpful messages
        for error in response_data['errors']:
            if "Int cannot represent non-integer value" in error['message']:
                print("\nTip: Make sure meter ID and asset ID are valid integers.")
            elif "Float cannot represent non-numeric value" in error['message']:
                print("\nTip: Make sure measurement value is a valid number.")
    else:
        print("Measurement added successfully!")
        print(measurement_response.text)
        
except json.JSONDecodeError:
    print("Error: Invalid response from API")
    print(measurement_response.text)


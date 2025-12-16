#!/usr/bin/env python3
"""
Google Location History JSON to GPX Converter

Converts Google Location History JSON files to GPX format with optional date filtering.
"""

import json
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys


def parse_timestamp(timestamp_value):
    """Convert timestamp to datetime object.

    Supports both millisecond timestamps and ISO 8601 format strings.
    """
    if timestamp_value is None:
        return None

    # Try parsing as integer (milliseconds)
    try:
        return datetime.fromtimestamp(int(timestamp_value) / 1000, tz=timezone.utc)
    except (ValueError, TypeError):
        pass

    # Try parsing as ISO 8601 string
    try:
        ts = str(timestamp_value)
        # Handle format: 2024-01-01T12:00:00.000Z
        if ts.endswith('Z'):
            ts = ts[:-1] + '+00:00'
        return datetime.fromisoformat(ts)
    except (ValueError, TypeError):
        pass

    return None


def e7_to_decimal(e7_value):
    """Convert E7 format (degrees * 10^7) to decimal degrees."""
    return float(e7_value) / 1e7


def parse_geo_uri(geo_uri):
    """Parse geo URI format (geo:lat,lon) to lat/lon tuple."""
    if not geo_uri or not geo_uri.startswith('geo:'):
        return None, None
    try:
        coords = geo_uri[4:].split(',')
        return float(coords[0]), float(coords[1])
    except (ValueError, IndexError):
        return None, None


def normalize_timeline_entry(entry):
    """Convert new Timeline format entry to normalized location format."""
    locations = []

    timestamp = entry.get('startTime') or entry.get('endTime')
    if not timestamp:
        return locations

    # Handle visit entries
    if 'visit' in entry:
        visit = entry['visit']
        top_candidate = visit.get('topCandidate', {})
        geo_uri = top_candidate.get('placeLocation')
        lat, lon = parse_geo_uri(geo_uri)
        if lat is not None and lon is not None:
            locations.append({
                'lat': lat,
                'lon': lon,
                'timestamp': timestamp,
            })

    # Handle activity entries (movement between locations)
    if 'activity' in entry:
        activity = entry['activity']

        # Start point
        start_geo = activity.get('start')
        start_lat, start_lon = parse_geo_uri(start_geo)
        if start_lat is not None and start_lon is not None:
            locations.append({
                'lat': start_lat,
                'lon': start_lon,
                'timestamp': entry.get('startTime'),
            })

        # End point
        end_geo = activity.get('end')
        end_lat, end_lon = parse_geo_uri(end_geo)
        if end_lat is not None and end_lon is not None:
            locations.append({
                'lat': end_lat,
                'lon': end_lon,
                'timestamp': entry.get('endTime'),
            })

    return locations


def create_gpx_header():
    """Create GPX file header."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" 
     creator="Location History to GPX Converter"
     xmlns="http://www.topografix.com/GPX/1/1"
     xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
     xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">
  <metadata>
    <name>Google Location History</name>
    <time>{}</time>
  </metadata>
  <trk>
    <name>Location History Track</name>
    <trkseg>
'''.format(datetime.now(timezone.utc).isoformat())


def create_gpx_footer():
    """Create GPX file footer."""
    return '''    </trkseg>
  </trk>
</gpx>
'''


def create_trackpoint(location):
    """Create a GPX trackpoint from a location object."""
    # Support both old format (latitudeE7/longitudeE7) and new format (lat/lon)
    if 'lat' in location and 'lon' in location:
        lat = location['lat']
        lon = location['lon']
    else:
        lat = e7_to_decimal(location.get('latitudeE7', 0))
        lon = e7_to_decimal(location.get('longitudeE7', 0))

    timestamp_value = location.get('timestampMs') or location.get('timestamp')

    if timestamp_value is None:
        return None

    dt = parse_timestamp(timestamp_value)
    if dt is None:
        return None
    time_str = dt.isoformat()

    # Build trackpoint XML
    trkpt = f'      <trkpt lat="{lat}" lon="{lon}">\n'

    # Add elevation if available
    if 'altitude' in location:
        trkpt += f'        <ele>{location["altitude"]}</ele>\n'

    # Add timestamp
    trkpt += f'        <time>{time_str}</time>\n'

    # Add accuracy as hdop if available (horizontal dilution of precision)
    if 'accuracy' in location:
        # Convert accuracy (meters) to approximate hdop value
        hdop = location['accuracy'] / 5  # Rough approximation
        trkpt += f'        <hdop>{hdop:.1f}</hdop>\n'

    trkpt += '      </trkpt>\n'

    return trkpt


def filter_by_date_range(locations, start_date=None, end_date=None):
    """Filter locations by date range."""
    filtered = []
    
    for location in locations:
        timestamp_ms = location.get('timestampMs') or location.get('timestamp')
        if timestamp_ms is None:
            continue
            
        dt = parse_timestamp(timestamp_ms)
        
        # Check date range
        if start_date and dt < start_date:
            continue
        if end_date and dt > end_date:
            continue
            
        filtered.append(location)
    
    return filtered


def convert_json_to_gpx(input_file, output_file, start_date=None, end_date=None):
    """Convert Google Location History JSON to GPX format."""
    print(f"Loading JSON file: {input_file}")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file - {e}", file=sys.stderr)
        return False
    except FileNotFoundError:
        print(f"Error: File not found - {input_file}", file=sys.stderr)
        return False
    
    # Get locations array (handle different JSON structures)
    locations = []

    if isinstance(data, list):
        # New Timeline format: top-level array with visit/activity entries
        print("Detected new Timeline format")
        for entry in data:
            locations.extend(normalize_timeline_entry(entry))
    elif isinstance(data, dict):
        # Old format: object with 'locations' array
        locations = data.get('locations', [])
        if not locations and 'timeline' in data:
            locations = data['timeline']

    if not locations:
        print("Error: No location data found in JSON file", file=sys.stderr)
        return False

    print(f"Found {len(locations)} location records")
    
    # Filter by date range if specified
    if start_date or end_date:
        locations = filter_by_date_range(locations, start_date, end_date)
        print(f"Filtered to {len(locations)} records within date range")
    
    if not locations:
        print("Warning: No locations found within the specified date range", file=sys.stderr)
        return False
    
    # Sort by timestamp (oldest first)
    def get_sort_key(loc):
        ts = loc.get('timestampMs') or loc.get('timestamp')
        dt = parse_timestamp(ts)
        return dt if dt else datetime.min.replace(tzinfo=timezone.utc)

    locations.sort(key=get_sort_key)
    
    # Write GPX file
    print(f"Writing GPX file: {output_file}")
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(create_gpx_header())
            
            count = 0
            for location in locations:
                trkpt = create_trackpoint(location)
                if trkpt:
                    f.write(trkpt)
                    count += 1
            
            f.write(create_gpx_footer())
        
        print(f"Success! Wrote {count} trackpoints to {output_file}")
        return True
        
    except IOError as e:
        print(f"Error: Could not write to file - {e}", file=sys.stderr)
        return False


def parse_date(date_string):
    """Parse date string in various formats."""
    formats = [
        '%Y-%m-%d',
        '%Y/%m/%d',
        '%Y%m%d',
        '%Y-%m-%d %H:%M:%S',
        '%Y/%m/%d %H:%M:%S',
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_string, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    
    raise ValueError(f"Could not parse date: {date_string}. Use format: YYYY-MM-DD")


def main():
    parser = argparse.ArgumentParser(
        description='Convert Google Location History JSON to GPX format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Basic conversion
  %(prog)s location_history.json output.gpx
  
  # Filter by date range
  %(prog)s location_history.json output.gpx --start 2024-01-01 --end 2024-12-31
  
  # Filter by start date only
  %(prog)s location_history.json output.gpx --start 2024-06-01
        '''
    )
    
    parser.add_argument('input', type=str,
                        help='Input JSON file (Google Location History)')
    parser.add_argument('output', type=str,
                        help='Output GPX file')
    parser.add_argument('--start', type=str, metavar='DATE',
                        help='Start date (format: YYYY-MM-DD)')
    parser.add_argument('--end', type=str, metavar='DATE',
                        help='End date (format: YYYY-MM-DD)')
    parser.add_argument('--version', action='version', version='%(prog)s 1.0')
    
    args = parser.parse_args()
    
    # Parse dates if provided
    start_date = None
    end_date = None
    
    try:
        if args.start:
            start_date = parse_date(args.start)
            print(f"Start date: {start_date.strftime('%Y-%m-%d')}")
        
        if args.end:
            end_date = parse_date(args.end)
            # Set to end of day
            end_date = end_date.replace(hour=23, minute=59, second=59)
            print(f"End date: {end_date.strftime('%Y-%m-%d')}")
            
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    
    # Convert
    success = convert_json_to_gpx(args.input, args.output, start_date, end_date)
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())

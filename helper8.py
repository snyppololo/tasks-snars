def convert_gps_coordinates(lat, lon, min_lat, max_lat, min_lon, max_lon):
    gps_lat = (lat-min_lat) / (max_lat - min_lat)
    gps_lon = (lon-min_lon) / (max_lon - min_lon)
    return gps_lat, gps_lon
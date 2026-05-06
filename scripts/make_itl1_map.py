import json
import geopandas as gpd

GEOJSON_FILE = "../src/itl1.geojson"
OUTPUT_FILE  = "../out/itl1_map.html"

CODE_FIELD = "ITL125CD"
NAME_FIELD = "ITL125NM"

COLOR_DEFAULT      = "#dde3ed"
COLOR_HOVER        = "#b8c4de"
COLOR_BORDER       = "#8fa0c8"
COLOR_BORDER_HOVER = "#2a52be"
COLOR_BG           = "#f5f4f0"

REGION_URLS = {
    "TLB": "https://example.com/regions/london",
    "TLC": "https://example.com/regions/yorkshire",
    "TLD": "https://example.com/regions/east-midlands",
    "TLE": "https://example.com/regions/west-midlands",
    "TLF": "https://example.com/regions/east",
    "TLG": "https://example.com/regions/south-east",
    "TLH": "https://example.com/regions/south-west",
    "TLI": "https://example.com/regions/north-east",
    "TLJ": "https://example.com/regions/north-west",
    "TLK": "https://example.com/regions/scotland",
    "TLL": "https://example.com/regions/wales",
    "TLM": "https://example.com/regions/northern-ireland",
}

# Load data file

gdf = gpd.read_file(GEOJSON_FILE)

if gdf.crs and gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

# Strip " (England)" or any "(anything)" suffix from region names
gdf[NAME_FIELD] = gdf[NAME_FIELD].str.replace(r'\s*\([^)]*\)', '', regex=True).str.strip()

# Attach URLs
gdf["url"] = gdf[CODE_FIELD].map(REGION_URLS).fillna("")

# Serialise only the columns we need — keeps the inlined JSON lean
geojson_dict = json.loads(gdf[[CODE_FIELD, NAME_FIELD, "url", "geometry"]].to_json())
geojson_str  = json.dumps(geojson_dict, separators=(",", ":"))

# Make HTML
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>UK ITL1 Regions</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    html, body {{
      height: 100%;
      width: 100%;
      background: {COLOR_BG};
      font-family: 'DM Sans', sans-serif;
      overflow: hidden;
    }}

    #map {{
      width: 100%;
      height: 100%;
      background: {COLOR_BG};
    }}

    .leaflet-control-attribution,
    .leaflet-control-zoom {{ display: none; }}

    #tooltip {{
      position: fixed;
      pointer-events: none;
      z-index: 1000;
      background: #ffffff;
      border: 1px solid #e0ddd6;
      border-radius: 4px;
      padding: 8px 12px;
      box-shadow: 0 2px 12px rgba(0,0,0,0.08);
      opacity: 0;
      transition: opacity 0.12s ease;
    }}
    #tooltip.visible {{ opacity: 1; }}
    #tooltip .name {{
      font-size: 13px;
      font-weight: 500;
      color: #1a1916;
    }}
    #tooltip .hint {{
      font-family: 'DM Mono', monospace;
      font-size: 10px;
      color: #6b6860;
      margin-top: 3px;
    }}
  </style>
</head>
<body>
  <div id="map"></div>
  <div id="tooltip">
    <div class="name" id="tt-name"></div>
    <div class="hint">Click to open ↗</div>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const GEOJSON    = {geojson_str};
    const CODE_FIELD = "{CODE_FIELD}";
    const NAME_FIELD = "{NAME_FIELD}";

    const map = L.map('map', {{
      zoomControl:       false,
      scrollWheelZoom:   true,
      dragging:          true,
      doubleClickZoom:   false,
      attributionControl:false,
    }});

    const tooltip = document.getElementById('tooltip');
    const ttName  = document.getElementById('tt-name');

    // Follow cursor
    document.addEventListener('mousemove', e => {{
      const pad = 14;
      let x = e.clientX + pad;
      let y = e.clientY + pad;
      if (x + tooltip.offsetWidth  > window.innerWidth)  x = e.clientX - tooltip.offsetWidth  - pad;
      if (y + tooltip.offsetHeight > window.innerHeight) y = e.clientY - tooltip.offsetHeight - pad;
      tooltip.style.left = x + 'px';
      tooltip.style.top  = y + 'px';
    }});

    const styleDefault = {{
      fillColor:   '{COLOR_DEFAULT}',
      fillOpacity: 0.85,
      color:       '{COLOR_BORDER}',
      weight:      1,
    }};

    const styleHover = {{
      fillColor:   '{COLOR_HOVER}',
      fillOpacity: 1,
      color:       '{COLOR_BORDER_HOVER}',
      weight:      1.5,
    }};

    const geojsonLayer = L.geoJSON(GEOJSON, {{
      style: () => styleDefault,

      onEachFeature(feature, layer) {{
        const props = feature.properties || {{}};
        const label = props[NAME_FIELD] || props[CODE_FIELD] || 'Unknown';
        const url   = props['url'] || '';

        layer.on('mouseover', () => {{
          layer.setStyle(styleHover);
          layer.bringToFront();
          ttName.textContent = label;
          tooltip.classList.add('visible');
        }});

        layer.on('mouseout', () => {{
          geojsonLayer.resetStyle(layer);
          tooltip.classList.remove('visible');
        }});

        layer.on('click', () => {{
          if (url) window.open(url, '_blank', 'noopener,noreferrer');
        }});
      }}
    }}).addTo(map);

    map.fitBounds(geojsonLayer.getBounds(), {{ padding: [12, 12] }});
  </script>
</body>
</html>"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Done — written to {OUTPUT_FILE}")
print(f"Regions loaded: {len(gdf)}")
print(f"Region names after cleaning: {sorted(gdf[NAME_FIELD].tolist())}")